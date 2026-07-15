#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批次匯出每個 ISSN 的隨機文章到獨立的 CSV/XLSX 檔案
"""

import psycopg2
import pandas as pd
from pathlib import Path
import logging
from datetime import datetime
import os

# 設定日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# 資料庫連線設定
DB_CONFIG = {
    'host': os.environ.get('DB_2025_HOST', '127.0.0.1'),
    'port': int(os.environ.get('DB_2025_PORT', '5432')),
    'database': os.environ.get('DB_2025_NAME', 'jo_lens_2025'),
    'user': os.environ.get('DB_2025_USER', ''),
    'password': os.environ.get('DB_2025_PASSWORD', '')
}

# 匯出設定 - 使用原始字串 (r'') 來避免反斜線轉義問題
OUTPUT_DIR = Path(os.environ.get('ARTICLE_EXPORT_DIR', './article_exports'))
OUTPUT_FORMAT = 'xlsx'  # 'csv' 或 'xlsx'

def create_temp_tables(conn):
    """執行 SQL 腳本建立臨時表"""
    logging.info("建立臨時表...")
    
    with conn.cursor() as cur:
        # Step 1: 建立 Top 10 分類表
        cur.execute("""
            DROP TABLE IF EXISTS temp_issn_top10_fields;
            
            CREATE TEMP TABLE temp_issn_top10_fields AS
            WITH field_counts AS (
                SELECT 
                    source_issn,
                    field_name,
                    COUNT(*) as field_count,
                    ROW_NUMBER() OVER (PARTITION BY source_issn ORDER BY COUNT(*) DESC) as rank
                FROM fields_of_study
                WHERE source_issn IS NOT NULL 
                  AND field_name IS NOT NULL
                GROUP BY source_issn, field_name
            )
            SELECT 
                source_issn,
                field_name,
                field_count
            FROM field_counts
            WHERE rank <= 10;
        """)
        
        # Step 2: 隨機選取 10 篇文章
        cur.execute("""
            DROP TABLE IF EXISTS temp_random_articles_per_issn;
            
            CREATE TEMP TABLE temp_random_articles_per_issn AS
            WITH ranked_articles AS (
                SELECT 
                    a.*,
                    f.field_name,
                    ROW_NUMBER() OVER (
                        PARTITION BY a.source_issn 
                        ORDER BY RANDOM()
                    ) as rn
                FROM articles a
                INNER JOIN fields_of_study f ON a.lens_id = f.lens_id AND a.source_issn = f.source_issn
                INNER JOIN temp_issn_top10_fields t ON f.source_issn = t.source_issn AND f.field_name = t.field_name
                WHERE a.source_issn IS NOT NULL
            )
            SELECT *
            FROM ranked_articles
            WHERE rn <= 10;
        """)
        
        conn.commit()
        logging.info("臨時表建立完成")

def get_issn_list(conn):
    """取得所有 ISSN 清單"""
    query = """
        SELECT DISTINCT source_issn
        FROM temp_random_articles_per_issn
        ORDER BY source_issn;
    """
    df = pd.read_sql(query, conn)
    return df['source_issn'].tolist()

def export_issn_data(conn, issn, output_dir, format='csv'):
    """匯出單一 ISSN 的資料"""
    query = """
        SELECT 
            source_issn,
            lens_id,
            title,
            abstract,
            volume,
            issue,
            start_page,
            end_page,
            author_count,
            publication_type,
            date_published,
            year_published,
            languages,
            references_count,
            references_resolved_count,
            is_open_access,
            oa_colour,
            oa_license,
            oa_landing_page_urls,
            scholarly_citations_count,
            field_name
        FROM temp_random_articles_per_issn
        WHERE source_issn = %s
        ORDER BY date_published DESC;
    """
    
    df = pd.read_sql(query, conn, params=(issn,))
    
    # 清理檔名中的特殊字元（Windows 不允許的字元）
    safe_issn = issn.replace('/', '_').replace('\\', '_').replace(':', '_').replace('*', '_').replace('?', '_').replace('"', '_').replace('<', '_').replace('>', '_').replace('|', '_')
    
    if format == 'xlsx':
        output_file = output_dir / f'export_{safe_issn}.xlsx'
        df.to_excel(output_file, index=False, engine='openpyxl')
    else:
        output_file = output_dir / f'export_{safe_issn}.csv'
        df.to_csv(output_file, index=False, encoding='utf-8-sig')  # 使用 utf-8-sig 讓 Excel 正確顯示中文
    
    return output_file, len(df)

def main():
    """主程式"""
    start_time = datetime.now()
    
    # 建立輸出目錄
    logging.info(f"準備建立輸出目錄: {OUTPUT_DIR}")
    try:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        logging.info(f"輸出目錄已建立或已存在: {OUTPUT_DIR.absolute()}")
    except Exception as e:
        logging.error(f"建立輸出目錄失敗: {e}")
        return
    
    # 連線資料庫
    logging.info("連線資料庫...")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
    except Exception as e:
        logging.error(f"資料庫連線失敗: {e}")
        return
    
    try:
        # 建立臨時表
        create_temp_tables(conn)
        
        # 取得 ISSN 清單
        issn_list = get_issn_list(conn)
        total_issn = len(issn_list)
        logging.info(f"找到 {total_issn} 個 ISSN 需要匯出")
        
        if total_issn == 0:
            logging.warning("沒有找到任何 ISSN 資料，請檢查資料表")
            return
        
        # 批次匯出
        success_count = 0
        total_articles = 0
        failed_issns = []
        
        for idx, issn in enumerate(issn_list, 1):
            try:
                output_file, article_count = export_issn_data(
                    conn, issn, OUTPUT_DIR, OUTPUT_FORMAT
                )
                success_count += 1
                total_articles += article_count
                
                if idx % 100 == 0 or idx == total_issn:
                    logging.info(
                        f"進度: {idx}/{total_issn} ({idx/total_issn*100:.1f}%) - "
                        f"成功: {success_count}, 總文章數: {total_articles}"
                    )
            except Exception as e:
                logging.error(f"匯出 ISSN {issn} 失敗: {e}")
                failed_issns.append(issn)
        
        # 完成統計
        elapsed = datetime.now() - start_time
        logging.info("=" * 60)
        logging.info(f"匯出完成!")
        logging.info(f"總 ISSN 數: {total_issn}")
        logging.info(f"成功匯出: {success_count}")
        logging.info(f"失敗數量: {len(failed_issns)}")
        if failed_issns:
            logging.info(f"失敗的 ISSN: {', '.join(failed_issns[:10])}" + 
                        (f" ...等 {len(failed_issns)} 個" if len(failed_issns) > 10 else ""))
        logging.info(f"總文章數: {total_articles}")
        logging.info(f"輸出格式: {OUTPUT_FORMAT.upper()}")
        logging.info(f"輸出目錄: {OUTPUT_DIR.absolute()}")
        logging.info(f"耗時: {elapsed}")
        logging.info("=" * 60)
        
    except Exception as e:
        logging.error(f"程式執行錯誤: {e}", exc_info=True)
    finally:
        conn.close()
        logging.info("資料庫連線已關閉")

if __name__ == '__main__':
    main()