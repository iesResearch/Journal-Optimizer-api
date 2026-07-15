import logging
# import asyncio  # Elasticsearch 已停用
# import ssl  # Elasticsearch 已停用
# import time  # Elasticsearch 已停用
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.pool import AsyncAdaptedQueuePool
# from elasticsearch import AsyncElasticsearch, ConnectionTimeout, TransportError
# from elasticsearch.exceptions import ConnectionError as ESConnectionError
# from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type, after_log
# import aiohttp
import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ========== 手動控制資料庫連接 ==========
if config.USE_2025_ONLY:
    # ===== 正式模式：只建立 2025 連接 =====
    async_engine_2025 = create_async_engine(
        config.DB_2025_URL,
        echo=False,
        pool_timeout=30,
        pool_size=20,
        max_overflow=50,
        poolclass=AsyncAdaptedQueuePool,
    )
    
    async_engine = async_engine_2025  # 主要引擎
    
    AsyncSessionLocal_2025 = sessionmaker(
        bind=async_engine_2025,
        expire_on_commit=False,
        class_=AsyncSession,
    )
    
    AsyncSessionLocal = AsyncSessionLocal_2025  # 主要會話

else:
    # ===== 開發模式：建立雙資料庫連接 =====
    # 2024 資料庫
    async_engine_2024 = create_async_engine(
        config.DB_2024_URL,
        echo=False,
        pool_timeout=30,
        pool_size=20,
        max_overflow=50,
        poolclass=AsyncAdaptedQueuePool,
    )
    
    # 2025 資料庫
    async_engine_2025 = create_async_engine(
        config.DB_2025_URL,
        echo=False,
        pool_timeout=30,
        pool_size=20,
        max_overflow=50,
        poolclass=AsyncAdaptedQueuePool,
    )
    
    async_engine = async_engine_2024  # 主要引擎指向 2024
    
    AsyncSessionLocal_2024 = sessionmaker(
        bind=async_engine_2024,
        expire_on_commit=False,
        class_=AsyncSession,
    )
    
    AsyncSessionLocal_2025 = sessionmaker(
        bind=async_engine_2025,
        expire_on_commit=False,
        class_=AsyncSession,
    )
    
    AsyncSessionLocal = AsyncSessionLocal_2024  # 主要會話指向 2024

# 其他變數
# ========== Elasticsearch 已停用 ==========
# es_client = None
# max_retries = 3
# retry_delay = 5
# last_connection_attempt = 0
# connection_cooldown = 60

Base = declarative_base()

# ========== 會話函數 ==========
async def get_async_db():
    if config.USE_2025_ONLY:
        db = AsyncSessionLocal_2025()
        try:
            logger.info('2025 DB 連線成功！')
            yield db
        finally:
            await db.close()
    else:
        db = AsyncSessionLocal_2024()
        try:
            logger.info('2024 DB 連線成功！')
            yield db
        finally:
            await db.close()

# 開發模式專用函數
if not config.USE_2025_ONLY:
    async def get_async_db_2024():
        db = AsyncSessionLocal_2024()
        try:
            logger.info('2024 DB 連線成功！')
            yield db
        finally:
            await db.close()

# 2025 資料庫函數（兩種模式都可用）
async def get_async_db_2025():
    db = AsyncSessionLocal_2025()
    try:
        logger.info('2025 DB 連線成功！')
        yield db
    finally:
        await db.close()

# ========== Elasticsearch 相關函數已停用 ==========
# 以下是原有的 Elasticsearch 相關函數，已註解
# @retry(
#     stop=stop_after_attempt(3),
#     wait=wait_exponential(multiplier=1, min=4, max=10),
#     retry=retry_if_exception_type((aiohttp.ClientError, ESConnectionError)),
#     after=after_log(logger, logging.WARNING)
# )
# async def create_es_client():
#     ssl_context = ssl.create_default_context()
#     ssl_context.check_hostname = False
#     ssl_context.verify_mode = ssl.CERT_NONE

#     hosts = [f"{config.REMOTE_ES_SCHEME}://{config.REMOTE_ES_HOST}:{config.REMOTE_ES_PORT}"]

#     try:
#         logger.info(f"Attempting to create Elasticsearch client with hosts: {hosts}")
#         client = AsyncElasticsearch(
#             hosts=hosts,
#             ssl_context=ssl_context,
#             request_timeout=180,
#             max_retries=5,
#             retry_on_timeout=True,
#             sniff_on_start=False,
#             sniff_on_connection_fail=False,
#         )
#         logger.info("Elasticsearch client created, testing connection...")
#         info = await client.info()
#         logger.info(f"Elasticsearch info: {info}")
#         return client
#     except ESConnectionError as e:
#         logger.error(f"Elasticsearch connection error: {str(e)}", exc_info=True)
#         raise
#     except Exception as e:
#         logger.error(f"Unexpected error creating Elasticsearch client: {str(e)}", exc_info=True)
#         raise

# async def check_es_connection(client):
#     try:
#         await client.ping()
#         return True
#     except Exception:
#         return False

# @retry(
#     stop=stop_after_attempt(3),
#     wait=wait_exponential(multiplier=1, min=4, max=10),
#     retry=retry_if_exception_type((ConnectionTimeout, TransportError, ESConnectionError, aiohttp.ClientError))
# )
# async def get_es_client():
#     global es_client, last_connection_attempt
#     current_time = time.time()
#     
#     if es_client is None or current_time - last_connection_attempt > connection_cooldown:
#         logger.info("Attempting to connect or reconnect to Elasticsearch...")
#         try:
#             new_client = await create_es_client()
#             es_client = new_client
#             last_connection_attempt = current_time
#             logger.info("Successfully connected to Elasticsearch")
#         except Exception as e:
#             logger.error(f"Failed to connect to Elasticsearch: {str(e)}")
#             last_connection_attempt = current_time
#             es_client = None
#             raise RuntimeError("Failed to connect to Elasticsearch")
#     
#     if es_client:
#         try:
#             await es_client.ping()
#             return es_client
#         except Exception as e:
#             logger.error(f"Error connecting to Elasticsearch: {str(e)}")
#             es_client = None
#             raise RuntimeError("Failed to connect to Elasticsearch")
#     else:
#         raise RuntimeError("Elasticsearch client is not initialized")

# async def close_es_client():
#     global es_client
#     if es_client:
#         await es_client.close()
#         logger.info("Elasticsearch client closed.")

# async def check_es_health():
#     client = await get_es_client()
#     try:
#         health = await client.cluster.health(wait_for_status='yellow', timeout='10s')
#         logger.info(f"Elasticsearch health status: {health['status']}")
#         return health['status'] in ('green', 'yellow')
#     except Exception as e:
#         logger.error(f"Elasticsearch health check failed: {str(e)}")
#         try:
#             info = await client.info()
#             logger.info(f"Elasticsearch info: {info}")
#         except Exception as info_e:
#             logger.error(f"Failed to get Elasticsearch info: {str(info_e)}")
#         
#         for host in client.transport.hosts:
#             try:
#                 await client.ping(host)
#                 logger.info(f"Successfully pinged host: {host}")
#             except Exception as ping_e:
#                 logger.error(f"Failed to ping host {host}: {str(ping_e)}")
#         
#         return False

# async def reconnect_es():
#     global es_client, last_connection_attempt
#     current_time = time.time()
#     
#     if current_time - last_connection_attempt < connection_cooldown:
#         logger.info("Reconnection attempt too soon, waiting...")
#         return False
#     
#     logger.info("Attempting to reconnect to Elasticsearch...")
#     try:
#         new_client = await create_es_client()
#         await new_client.ping()
#         es_client = new_client
#         last_connection_attempt = current_time
#         logger.info("Successfully reconnected to Elasticsearch")
#         return True
#     except Exception as e:
#         logger.error(f"Failed to reconnect to Elasticsearch: {str(e)}")
#         last_connection_attempt = current_time
#         return False
