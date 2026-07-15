import sys
import os
import time
import asyncio
import gc
from elasticsearch import AsyncElasticsearch
from elasticsearch.helpers import async_bulk, BulkIndexError,async_streaming_bulk
from elasticsearch.exceptions import ConnectionTimeout, TransportError
import logging
import re
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import select, func
from db import get_async_db, get_es_client
from models.year_2024.jo_abstract import JOMetaAbstractModel
from bs4 import BeautifulSoup
import json
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type, after_log
from functools import wraps

# Add the parent directory to the Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 設置日誌級別
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# 禁用其他模組的日誌
logging.getLogger('sqlalchemy.engine').setLevel(logging.WARNING)
logging.getLogger('elastic_transport').setLevel(logging.ERROR)

# 定義顏色代碼
BLUE = '\033[94m'
GREEN = '\033[92m'
YELLOW = '\033[93m'
RED = '\033[91m'
ENDC = '\033[0m'
BOLD = '\033[1m'

CHECKPOINT_FILE = 'indexing_checkpoint.json'
FAILED_BATCHES_FILE = 'failed_batches.json'

# 
BATCH_SIZE = 500  # 並不是越小越好，太小的數字反而會導致timeout
# 要注意gc.collect()的機制太過頻繁也會timeout
BULK_SIZE = 20  # Reduce from 20

# 修改常量
INDEX_1 = "jo_meta_abstract"
INDEX_PREFIX = "jo_meta_abstract_"
ALIAS_NAME = "jo_meta_abstract_all"
MAX_DOCS_PER_INDEX = 4000000  # 400萬筆文檔

# 新增全局變量
RECONNECT_INTERVAL = 7200  # 2小時，單位為秒
PROCESSED_THRESHOLD = 1000000  # 處理100萬條記錄後重新連接

def process_abstract(abstract_text):
    if not abstract_text:
        return ""
    try:
        # Check if the abstract_text is actually a file path
        if os.path.isfile(abstract_text):
            with open(abstract_text, 'r', encoding='utf-8') as file:
                abstract_text = file.read()
        
        soup = BeautifulSoup(abstract_text, 'html.parser')
        full_abstract = soup.get_text(strip=True)
        full_abstract = re.sub(r'\s+', ' ', full_abstract)
        full_abstract = re.sub(r'\b(Abb\.|Fig\.)\s*\d+\b', '', full_abstract)
        return full_abstract.strip()
    except Exception as e:
        logger.error(f"Error processing abstract: {str(e)}")
        return ""

def save_checkpoint(last_id):
    try:
        with open(CHECKPOINT_FILE, 'w') as f:
            json.dump({'last_id': last_id}, f)
        logger.info(f"Checkpoint saved: ID {last_id}")
    except IOError as e:
        logger.error(f"Error saving checkpoint: {str(e)}")

def load_checkpoint():
    if not os.path.exists(CHECKPOINT_FILE):
        logger.info(f"Checkpoint file not found. Starting from the beginning.")
        return {'last_id': 0}
    
    try:
        with open(CHECKPOINT_FILE, 'r') as f:
            checkpoint = json.load(f)
        logger.info(f"Checkpoint loaded: {checkpoint}")
        return checkpoint
    except (IOError, json.JSONDecodeError) as e:
        logger.error(f"Error loading checkpoint: {str(e)}")
        return {'last_id': 0}

def save_failed_batch(batch):
    with open(FAILED_BATCHES_FILE, 'a') as f:
        for item in batch:
            json.dump({'issn': item.issn, 'lens_id': item.lens_id}, f)
            f.write('\n')
    logger.warning(f"Failed batch appended to {FAILED_BATCHES_FILE}")

def adaptive_backoff(max_time=60, initial_batch_size=BATCH_SIZE):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            nonlocal initial_batch_size
            batch_size = initial_batch_size
            start_time = time.time()
            result = await func(*args, **kwargs)
            elapsed_time = time.time() - start_time
            
            if elapsed_time > max_time:
                # Reduce batch size if processing time exceeds max_time
                batch_size = max(1, batch_size // 2)
                logger.warning(f"Reducing batch size to {batch_size} due to long processing time")
                await asyncio.sleep(min(elapsed_time, 60))  # Add delay, max 60 seconds
            elif elapsed_time < max_time / 2:
                # Increase batch size if processing time is less than half of max_time
                batch_size = min(initial_batch_size, batch_size * 2)
                logger.info(f"Increasing batch size to {batch_size}")
            
            return result, batch_size
        return wrapper
    return decorator

@adaptive_backoff(max_time=30, initial_batch_size=BATCH_SIZE)
@retry(
    stop=stop_after_attempt(20),
    wait=wait_exponential(multiplier=1, min=4, max=600),
    retry=retry_if_exception_type((asyncio.TimeoutError, ConnectionTimeout, TransportError, asyncio.exceptions.TimeoutError)),
    after=after_log(logger, logging.WARNING),
    reraise=True
)
async def index_abstracts_bulk(es, abstracts):
    global BATCH_SIZE
    actions = []
    skipped_count = 0
    current_index = await get_current_index(es)
    await create_index_if_not_exists(es, current_index)
    
    last_processed_id = None
    
    for abstract in abstracts:
        if abstract.abstract:
            doc_id = f"{abstract.issn}_{abstract.lens_id}"
            
            # 檢查所有相關索引
            exists = False
            for index in [INDEX_1] + [f"{INDEX_PREFIX}{i}" for i in range(1, 100)]:
                if await es.indices.exists(index=index):
                    if await es.exists(index=index, id=doc_id):
                        exists = True
                        break
                else:
                    break
            
            if not exists:
                actions.append({
                    "_index": current_index,
                    "_id": doc_id,
                    "_source": {
                        "issn": abstract.issn,
                        "lens_id": abstract.lens_id,
                        "full_abstract": process_abstract(abstract.abstract)
                    }
                })
            else:
                skipped_count += 1
                logger.info(f"Skipping existing document: {doc_id}")
            
            last_processed_id = abstract.id
    
    success_count = 0
    if actions:
        try:
            success, errors = await async_bulk(
                es, actions, chunk_size=BULK_SIZE, max_retries=10,
                initial_backoff=5, max_backoff=60, request_timeout=600,
                stats_only=True
            )
            success_count = success
            logger.info(f"Successfully indexed {success_count} new documents to {current_index}")
            if errors:
                logger.warning(f"Encountered {errors} errors during bulk indexing")
        except BulkIndexError as e:
            logger.error(f"Bulk indexing error: {str(e)}")
            for error in e.errors:
                logger.error(f"Error details: {error}")
            BATCH_SIZE = max(BATCH_SIZE // 2, 10)
        except (ConnectionTimeout, TransportError, asyncio.exceptions.TimeoutError) as e:
            logger.error(f"Connection error in bulk indexing: {str(e)}")
            BATCH_SIZE = max(BATCH_SIZE // 2, 10)
            await asyncio.sleep(60)
            raise
        except Exception as e:
            logger.error(f"Unexpected error in bulk indexing: {str(e)}", exc_info=True)
            BATCH_SIZE = max(BATCH_SIZE // 2, 10)
            raise
    
    total_processed = success_count + skipped_count
    return (total_processed, skipped_count, last_processed_id), BATCH_SIZE

async def fetch_abstracts(db, batch_size=BATCH_SIZE):
    total_count = await db.scalar(select(func.max(JOMetaAbstractModel.id)))
    logger.info(f"Total abstracts to process: {total_count}")
    
    checkpoint = load_checkpoint()
    last_id = checkpoint['last_id']
    logger.info(f"Resuming from ID: {last_id}")
    
    while True:
        query = select(JOMetaAbstractModel.id, JOMetaAbstractModel.issn, JOMetaAbstractModel.lens_id, JOMetaAbstractModel.abstract)\
            .where(JOMetaAbstractModel.id > last_id)\
            .order_by(JOMetaAbstractModel.id)\
            .limit(batch_size)
        result = await db.execute(query)
        batch = result.fetchall()
        if not batch:
            break
        yield batch
        last_id = batch[-1].id
        save_checkpoint(last_id)

async def estimate_indexing_time(db):
    total_count = await db.scalar(select(func.max(JOMetaAbstractModel.id)))
    
    estimated_batches_per_worker_per_minute = 1
    estimated_batches_per_minute = estimated_batches_per_worker_per_minute
    estimated_records_per_minute = estimated_batches_per_minute * BATCH_SIZE

    estimated_minutes = total_count / estimated_records_per_minute
    estimated_hours = estimated_minutes / 60 * 1.2  # 增加 20% 的预估时间

    print(f"{BOLD}{YELLOW}Estimated indexing time:{ENDC}")
    print(f"{BOLD}{YELLOW}Total records: {total_count}{ENDC}")
    print(f"{BOLD}{YELLOW}Batch size: {BATCH_SIZE}{ENDC}")
    print(f"{BOLD}{YELLOW}Estimated processing speed: {estimated_records_per_minute:.2f} records/minute{ENDC}")
    print(f"{BOLD}{YELLOW}Estimated time: {estimated_hours:.2f} hours ({estimated_minutes:.0f} minutes){ENDC}")
    print(f"{BOLD}{BLUE}{'='*50}{ENDC}\n")

    return total_count


async def check_es_health(es):
    try:
        health = await es.cluster.health()
        logger.info(f"Cluster health: {health['status']}")
        stats = await es.nodes.stats()
        high_memory_usage = False
        for node_id, node_stats in stats['nodes'].items():
            memory_usage = node_stats['os']['mem']['used_percent']
            logger.info(f"Node {node_id} Memory usage: {memory_usage}%")
            if memory_usage > 92:
                high_memory_usage = True
                logger.warning(f"High memory usage detected on node {node_id}: {memory_usage}%")
        
        if high_memory_usage:
            for pause in [10, 30, 60]:  # 漸進式增加暫停時間
                logger.warning(f"High memory usage detected. Pausing indexing for {pause} seconds.")
                await asyncio.sleep(pause)
                gc.collect()  # 主動調用垃圾回收
                
                # 重新檢查記憶體使用情況
                stats = await es.nodes.stats()
                if all(node_stats['os']['mem']['used_percent'] <= 92 for node_stats in stats['nodes'].values()):
                    logger.info("Memory usage has decreased. Resuming indexing.")
                    break
            else:
                logger.warning("Memory usage still high after pauses. Reducing batch size.")
                global BATCH_SIZE
                BATCH_SIZE = max(BATCH_SIZE // 2, 10)
                logger.info(f"Reduced batch size to {BATCH_SIZE}")
    except Exception as e:
        logger.error(f"Error checking ES health: {str(e)}")

async def create_index_if_not_exists(es, index_name):
    if not await es.indices.exists(index=index_name):
        await es.indices.create(index=index_name, body={
            "settings": {
                "number_of_shards": 5,  # 設置分片數
                "number_of_replicas": 1
            },
            "mappings": {
                "properties": {
                    "issn": {"type": "keyword"},
                    "lens_id": {"type": "keyword"},
                    "full_abstract": {"type": "text"}
                }
            }
        })
        logger.info(f"Created index: {index_name}")

async def setup_alias(es):
    indices = await es.cat.indices(format="json")
    existing_indices = [idx['index'] for idx in indices if idx['index'].startswith(INDEX_PREFIX) or idx['index'] == INDEX_1]
    
    print(f"Existing indices: {existing_indices}")  # Add this line
    
    if not await es.indices.exists_alias(name=ALIAS_NAME):
        await es.indices.put_alias(index=existing_indices, name=ALIAS_NAME)
        logger.info(f"Created alias: {ALIAS_NAME}")
    else:
        current_indices = await es.indices.get_alias(name=ALIAS_NAME)
        print(f"Current indices for alias {ALIAS_NAME}: {current_indices}")  # Add this line
        current_indices = list(current_indices.keys())
        indices_to_add = set(existing_indices) - set(current_indices)
        if indices_to_add:
            await es.indices.update_aliases(body={
                "actions": [
                    {"add": {"index": index, "alias": ALIAS_NAME}}
                    for index in indices_to_add
                ]
            })
            logger.info(f"Updated alias: {ALIAS_NAME} with new indices: {indices_to_add}")

async def get_current_index(es):
    # 首先檢查 jo_meta_abstract
    if await es.indices.exists(index=INDEX_1):
        doc_count = int((await es.count(index=INDEX_1))['count'])
        if doc_count < MAX_DOCS_PER_INDEX:
            return INDEX_1
    
    # 如果 jo_meta_abstract 已滿或不存在，檢查其他索引
    indices = await es.cat.indices(format="json")
    existing_indices = [idx['index'] for idx in indices if idx['index'].startswith(INDEX_PREFIX)]
    existing_indices.sort(reverse=True)
    
    if not existing_indices:
        return f"{INDEX_PREFIX}1"
    
    current_index = existing_indices[0]
    doc_count = int((await es.count(index=current_index))['count'])
    
    if doc_count >= MAX_DOCS_PER_INDEX:
        new_index_number = int(current_index.split('_')[-1]) + 1
        return f"{INDEX_PREFIX}{new_index_number}"
    
    return current_index

async def index_abstracts(recreate_index=False):
    try:
        while True:  # 添加外層循環
            async for db in get_async_db():
                total_count = await estimate_indexing_time(db)
                
                async for es in get_es_client():
                    try:
                        # 設置別名
                        await setup_alias(es)

                        start_time = time.time()
                        total_processed = 0
                        total_successful = 0
                        total_skipped = 0

                        last_processed_id = load_checkpoint()['last_id']
                        batch_size = BATCH_SIZE
                        async for batch in fetch_abstracts(db, batch_size):
                            try:
                                print(f"Processing batch of size: {len(batch)}")
                                result, new_batch_size = await index_abstracts_bulk(es, batch)
                                
                                # 修改這部分
                                if isinstance(result, tuple):
                                    if len(result) == 3:
                                        processed_count, skipped_count, last_processed_id = result
                                    elif len(result) == 2 and isinstance(result[0], tuple) and len(result[0]) == 3:
                                        processed_count, skipped_count, last_processed_id = result[0]
                                    else:
                                        logger.error(f"Unexpected result format: {result}")
                                        processed_count, skipped_count, last_processed_id = 0, 0, None
                                else:
                                    logger.error(f"Unexpected result format: {result}")
                                    processed_count, skipped_count, last_processed_id = 0, 0, None
                                
                                success_count = processed_count - skipped_count
                                print(f"Success count: {success_count}, Skipped count: {skipped_count}, Last processed ID: {last_processed_id}")

                                total_processed += processed_count
                                total_successful += success_count
                                total_skipped += skipped_count
                                batch_size = new_batch_size  # Update batch size for next iteration
                                
                                print(f"Total processed: {total_processed}, Total successful: {total_successful}, Total skipped: {total_skipped}")
                                
                                if last_processed_id:
                                    save_checkpoint(last_processed_id)
                            except Exception as e:
                                print(f"Error processing batch: {str(e)}")
                                logger.error(f"Error processing batch: {str(e)}", exc_info=True)
                                save_failed_batch(batch)
                            
                            # 添加新的背压控制逻辑
                            failure_count = total_processed - total_successful - total_skipped
                            failure_rate = failure_count / total_processed if total_processed > 0 else 0
                            if failure_rate > 0.1:  # If more than 10% of requests are failing
                                pause_time = min(60, int(failure_rate * 600))  # Scale pause time with failure rate, max 60 seconds
                                logger.warning(f"High failure rate ({failure_rate:.2%}), pausing for {pause_time} seconds")
                                await asyncio.sleep(pause_time)
                            
                            # 每处理 5 个批次，暂停一下
                            if total_processed % (BATCH_SIZE * 500) == 0:
                                logger.info("Taking a short break to allow Elasticsearch to catch up")
                                await asyncio.sleep(5)  # 減少休息時間
                                print("Taking a short break to allow Elasticsearch to catch up")
                                # 移除 gc.collect()，因為它可能導致不必要的暫停

                            # 新增：更頻繁但更短的休息
                            elif total_processed % (BATCH_SIZE * 100) == 0:
                                await asyncio.sleep(1)

                            # Calculate current_speed here
                            elapsed_time = time.time() - start_time
                            current_speed = total_processed / elapsed_time if elapsed_time > 0 else 0

                            # 新增：動態調整休息頻率
                            if current_speed < 100:  # 如果處理速度低於每秒100條
                                await asyncio.sleep(0.1)  # 短暫休息0.1秒

                            # 打印进度
                            progress = (total_processed / total_count) * 100
                            estimated_total_time = total_count / current_speed if current_speed > 0 else 0
                            estimated_remaining_time = estimated_total_time - elapsed_time
                            
                            print(f"\n{BOLD}{BLUE}{'='*50}{ENDC}")
                            print(f"{BOLD}{GREEN}Progress: {total_processed}/{total_count} ({progress:.2f}%){ENDC}")
                            print(f"{BOLD}{GREEN}Successful: {total_successful}/{total_processed}{ENDC}")
                            print(f"{BOLD}{YELLOW}Skipped: {total_skipped}{ENDC}")
                            print(f"{BOLD}{RED}Failed: {failure_count}{ENDC}")
                            print(f"{BOLD}{YELLOW}Current speed: {current_speed:.2f} records/second{ENDC}")
                            print(f"{BOLD}{YELLOW}Estimated time remaining: {estimated_remaining_time/3600:.2f} hours{ENDC}")
                            print(f"{BOLD}{BLUE}{'='*50}{ENDC}\n")

                            # 添加 Elasticsearch 健康检查
                            if total_processed % 1000 == 0:
                                await check_es_health(es)

                            # 添加重新連接的邏輯
                            current_time = time.time()
                            if current_time - start_time > 3600:  # 每小時重新連接
                                logger.info("Reconnecting after one hour of processing")
                                break

                        if current_time - start_time > 3600:
                            logger.info("Reconnecting to database and Elasticsearch")
                            await db.close()
                            break
                        
                    finally:
                        # No need to close es here, it's handled by get_es_client
                        pass

                if current_time - start_time <= 3600:
                    break  # 如果不是因為重連而退出，則結束整個過程

    except KeyboardInterrupt:
        logger.warning("Process interrupted by user")
    except Exception as e:
        print(f"\n{BOLD}{RED}{'='*50}{ENDC}")
        print(f"{BOLD}{RED}An error occurred: {str(e)}{ENDC}")
        print(f"{BOLD}{RED}{'='*50}{ENDC}\n")
        logger.error(f"Indexing process failed: {str(e)}", exc_info=True)
    finally:
        if 'db' in locals():
            await db.close()
        logger.info("Indexing process completed")

if __name__ == "__main__":
    asyncio.run(index_abstracts())