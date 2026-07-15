#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Batch Export with Memory Optimization - Process ISSN one by one
"""

import psycopg2
import csv
import logging
import os
from pathlib import Path
from datetime import datetime

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# Database Configuration
DB_CONFIG = {
    'host': os.environ.get('DB_2025_HOST', '127.0.0.1'),
    'port': int(os.environ.get('DB_2025_PORT', '5432')),
    'database': os.environ.get('DB_2025_NAME', 'jo_lens_2025'),
    'user': os.environ.get('DB_2025_USER', ''),
    'password': os.environ.get('DB_2025_PASSWORD', '')
}

# Export Configuration
OUTPUT_DIR = Path(os.environ.get('ARTICLE_EXPORT_DIR', './article_exports'))

def get_all_issns(conn):
    """Get all unique ISSNs from fields_of_study"""
    logging.info("[1/3] Getting all ISSNs...")
    
    with conn.cursor() as cur:
        cur.execute("""
            SELECT DISTINCT source_issn
            FROM fields_of_study
            WHERE source_issn IS NOT NULL
            ORDER BY source_issn;
        """)
        issn_list = [row[0] for row in cur.fetchall()]
    
    logging.info(f"Found {len(issn_list)} unique ISSNs")
    return issn_list

def get_top10_fields_for_issn(conn, issn):
    """Get top 10 fields for a single ISSN"""
    with conn.cursor() as cur:
        cur.execute("""
            SELECT field_name
            FROM (
                SELECT 
                    field_name,
                    COUNT(*) as field_count,
                    ROW_NUMBER() OVER (ORDER BY COUNT(*) DESC) as rank
                FROM fields_of_study
                WHERE source_issn = %s
                  AND field_name IS NOT NULL
                GROUP BY field_name
            ) t
            WHERE rank <= 10;
        """, (issn,))
        return [row[0] for row in cur.fetchall()]

def get_random_articles_for_issn(conn, issn, top_fields):
    """Get random 10 articles per field (up to 100 total) for a single ISSN"""
    if not top_fields:
        return []
    
    all_articles = []
    
    with conn.cursor() as cur:
        # For each top field, get 10 random articles
        for field_name in top_fields:
            cur.execute("""
                SELECT 
                    a.source_issn, a.lens_id, a.title, a.abstract, 
                    a.volume, a.issue, a.start_page, a.end_page,
                    a.author_count, a.publication_type,
                    a.date_published, a.year_published, a.languages,
                    a.references_count, a.references_resolved_count,
                    a.is_open_access, a.oa_colour, a.oa_license,
                    a.oa_landing_page_urls, a.scholarly_citations_count,
                    f.field_name
                FROM articles a
                INNER JOIN fields_of_study f 
                    ON a.lens_id = f.lens_id 
                    AND a.source_issn = f.source_issn
                WHERE a.source_issn = %s
                  AND f.field_name = %s
                ORDER BY RANDOM()
                LIMIT 10;
            """, (issn, field_name))
            
            articles = cur.fetchall()
            all_articles.extend(articles)
    
    return all_articles

def export_issn_data(conn, issn, output_dir):
    """Process and export single ISSN"""
    # Get top 10 fields
    top_fields = get_top10_fields_for_issn(conn, issn)
    
    if not top_fields:
        return None, 0
    
    # Get random articles
    articles = get_random_articles_for_issn(conn, issn, top_fields)
    
    if not articles:
        return None, 0
    
    # Export to CSV
    safe_issn = issn.replace('/', '_').replace('\\', '_').replace(':', '_').replace('*', '_').replace('?', '_').replace('"', '_').replace('<', '_').replace('>', '_').replace('|', '_')
    output_file = output_dir / f'export_{safe_issn}.csv'
    
    with open(output_file, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        
        # Write header
        writer.writerow([
            'source_issn', 'lens_id', 'title', 'abstract', 'volume', 'issue',
            'start_page', 'end_page', 'author_count', 'publication_type',
            'date_published', 'year_published', 'languages',
            'references_count', 'references_resolved_count',
            'is_open_access', 'oa_colour', 'oa_license',
            'oa_landing_page_urls', 'scholarly_citations_count', 'field_name'
        ])
        
        # Write rows
        writer.writerows(articles)
    
    return output_file, len(articles)

def main():
    """Main function"""
    start_time = datetime.now()
    
    # Create output directory
    logging.info(f"Output directory: {OUTPUT_DIR}")
    try:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        logging.error(f"Failed to create output directory: {e}")
        return
    
    # Connect to database
    logging.info("Connecting to database...")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        # Disable parallel queries to save memory
        with conn.cursor() as cur:
            cur.execute("SET max_parallel_workers_per_gather = 0;")
            cur.execute("SET work_mem = '128MB';")
        conn.commit()
    except Exception as e:
        logging.error(f"Database connection failed: {e}")
        return
    
    try:
        # Get all ISSNs
        issn_list = get_all_issns(conn)
        
        if not issn_list:
            logging.warning("No ISSN found")
            return
        
        # Process each ISSN
        logging.info(f"[2/3] Processing {len(issn_list)} ISSNs...")
        success_count = 0
        total_articles = 0
        failed_issns = []
        skipped_count = 0
        
        for idx, issn in enumerate(issn_list, 1):
            try:
                result = export_issn_data(conn, issn, OUTPUT_DIR)
                
                if result[0] is None:
                    skipped_count += 1
                else:
                    success_count += 1
                    total_articles += result[1]
                
                # Show progress
                if idx % 100 == 0 or idx == len(issn_list):
                    elapsed = (datetime.now() - start_time).total_seconds()
                    percent = (idx / len(issn_list)) * 100
                    logging.info(
                        f"Progress: {idx}/{len(issn_list)} ({percent:.1f}%) - "
                        f"Success: {success_count}, Skipped: {skipped_count}, "
                        f"Articles: {total_articles}, Time: {int(elapsed)}s"
                    )
            except Exception as e:
                logging.error(f"Failed to process ISSN {issn}: {e}")
                failed_issns.append(issn)
        
        # Final statistics
        total_time = (datetime.now() - start_time).total_seconds()
        
        logging.info("=" * 60)
        logging.info("[3/3] Export completed!")
        logging.info(f"Total ISSNs: {len(issn_list)}")
        logging.info(f"Success: {success_count}")
        logging.info(f"Skipped (no data): {skipped_count}")
        logging.info(f"Failed: {len(failed_issns)}")
        if failed_issns:
            logging.info(f"Failed ISSNs: {', '.join(failed_issns[:10])}" + 
                        (f" ...and {len(failed_issns)-10} more" if len(failed_issns) > 10 else ""))
        logging.info(f"Total Articles: {total_articles}")
        logging.info(f"Output Directory: {OUTPUT_DIR.absolute()}")
        logging.info(f"Total Time: {int(total_time)}s ({int(total_time/60)}m {int(total_time%60)}s)")
        logging.info("=" * 60)
        
    except Exception as e:
        logging.error(f"Program error: {e}", exc_info=True)
    finally:
        conn.close()
        logging.info("Database connection closed")

if __name__ == '__main__':
    main()