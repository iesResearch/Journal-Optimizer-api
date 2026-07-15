import sys
import os

# Add the parent directory to the Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from db import get_es_client
import logging

logger = logging.getLogger(__name__)

async def check_and_create_index():
    async for es_client in get_es_client():
        index_name = "jo_meta_abstract"
        try:
            if await es_client.indices.exists(index=index_name):
                logger.info(f"Index '{index_name}' already exists")
                # 獲取索引中的文檔數量
                count = await es_client.count(index=index_name)
                logger.info(f"Document count in '{index_name}': {count['count']}")
            else:
                logger.info(f"Index '{index_name}' does not exist. Creating...")
                # 創建索引
                await es_client.indices.create(index=index_name, body={
                    "settings": {
                        "number_of_shards": 1,
                        "number_of_replicas": 1
                    },
                    "mappings": {
                        "properties": {
                            "issn": {"type": "keyword"},
                            "lens_id": {"type": "keyword"},
                            "abstract_introduction": {"type": "text", "analyzer": "standard"},
                            "abstract_method": {"type": "text", "analyzer": "standard"},
                            "abstract_results": {"type": "text", "analyzer": "standard"},
                            "abstract_conclusion": {"type": "text", "analyzer": "standard"},
                            "full_abstract": {"type": "text", "analyzer": "standard"},
                            "copyright": {"type": "text", "analyzer": "standard"}
                        }
                    }
                })
                logger.info(f"Index '{index_name}' created successfully")
        except Exception as e:
            logger.error(f"An error occurred while checking/creating the index: {str(e)}")
            raise

async def delete_index():
    async for es in get_es_client():
        if await es.indices.exists(index="jo_meta_abstract"):
            await es.indices.delete(index="jo_meta_abstract")
            logger.info("Existing index 'jo_meta_abstract' deleted.")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(check_and_create_index())