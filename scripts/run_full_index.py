import sys
import os
import asyncio
import logging
from argparse import ArgumentParser

# Add the parent directory to the Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from create_index import check_and_create_index, delete_index
from index_abstracts import index_abstracts, CHECKPOINT_FILE

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def run_full_indexing(recreate_index=False):
    try:
        # 步驟 1: 檢查並創建索引
        logger.info("Step 1: Checking and creating index...")
        if recreate_index:
            logger.info("Recreating index...")
            await delete_index()
            await check_and_create_index()
            # 刪除檢查點文件
            if os.path.exists(CHECKPOINT_FILE):
                os.remove(CHECKPOINT_FILE)
                logger.info("Checkpoint file deleted due to index recreation.")
        else:
            await check_and_create_index()
        
        # 步驟 2: 索引數據
        logger.info("Step 2: Indexing abstracts...")
        await index_abstracts(recreate_index)
        
        logger.info("Full indexing process completed successfully.")
    except Exception as e:
        logger.error(f"An error occurred during the indexing process: {str(e)}")

if __name__ == "__main__":
    parser = ArgumentParser(description="Run full indexing process")
    parser.add_argument("--recreate", action="store_true", help="Recreate the index before indexing")
    args = parser.parse_args()

    asyncio.run(run_full_indexing(args.recreate))