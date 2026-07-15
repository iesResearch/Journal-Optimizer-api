#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
重新命名 export_*.csv 並準備上傳到知識庫
"""

import os
import shutil
import logging
from pathlib import Path
from datetime import datetime

# 設定日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Public-safe configuration: directories come from the environment.
SOURCE_DIR = Path(os.environ.get("RENAME_SOURCE_DIR", "./article"))
RENAMED_DIR = Path(os.environ.get("RENAMED_DIR", "./article_exports_renamed"))

def rename_export_files(source_dir: Path, target_dir: Path):
    """
    重新命名檔案：export_00019909.csv -> 00019909.csv
    """
    logger.info(f"Source directory: {source_dir}")
    logger.info(f"Target directory: {target_dir}")
    
    # 建立目標目錄
    target_dir.mkdir(parents=True, exist_ok=True)
    
    # 掃描所有 export_*.csv 檔案
    csv_files = list(source_dir.glob('export_*.csv'))
    total_files = len(csv_files)
    
    logger.info(f"Found {total_files} files to rename")
    
    if total_files == 0:
        logger.warning("No files found matching pattern 'export_*.csv'")
        return 0
    
    renamed_count = 0
    skipped_count = 0
    
    for idx, csv_file in enumerate(csv_files, 1):
        try:
            # 移除 "export_" 前綴
            old_name = csv_file.name
            
            if old_name.startswith('export_'):
                new_name = old_name.replace('export_', '', 1)
            else:
                new_name = old_name
            
            # 目標檔案路徑
            target_file = target_dir / new_name
            
            # 如果目標檔案已存在，跳過
            if target_file.exists():
                logger.debug(f"Skipped (already exists): {new_name}")
                skipped_count += 1
                continue
            
            # 複製並重新命名
            shutil.copy2(csv_file, target_file)
            renamed_count += 1
            
            # 每處理 100 個檔案顯示一次進度
            if idx % 100 == 0 or idx == total_files:
                logger.info(f"Progress: {idx}/{total_files} ({idx/total_files*100:.1f}%) - Renamed: {renamed_count}, Skipped: {skipped_count}")
        
        except Exception as e:
            logger.error(f"Failed to rename {csv_file.name}: {e}")
    
    logger.info("=" * 60)
    logger.info("Rename completed!")
    logger.info(f"Total files: {total_files}")
    logger.info(f"Renamed: {renamed_count}")
    logger.info(f"Skipped: {skipped_count}")
    logger.info(f"Target directory: {target_dir.absolute()}")
    logger.info("=" * 60)
    
    return renamed_count

def main():
    """主程式"""
    start_time = datetime.now()
    
    logger.info("Starting file rename process...")
    
    # 檢查來源目錄是否存在
    if not SOURCE_DIR.exists():
        logger.error(f"Source directory does not exist: {SOURCE_DIR}")
        return
    
    # 執行重新命名
    renamed_count = rename_export_files(SOURCE_DIR, RENAMED_DIR)
    
    # 計算總耗時
    elapsed = (datetime.now() - start_time).total_seconds()
    logger.info(f"Total time: {int(elapsed)}s ({int(elapsed/60)}m {int(elapsed%60)}s)")
    
    if renamed_count > 0:
        logger.info("\n" + "=" * 60)
        logger.info("Next step: Upload to knowledge base")
        logger.info("=" * 60)
        logger.info("Set environment variables for the upload script:")
        logger.info(f"  FILES_DIRECTORY={RENAMED_DIR}")
        logger.info("  MAIAGENT_API_KEY=<your-api-key>")
        logger.info("  MAIAGENT_KB_ID=<your-knowledge-base-id>")
        logger.info("\nThen run:")
        logger.info("  python upload_to_kb.py")
        logger.info("=" * 60)

if __name__ == '__main__':
    main()
