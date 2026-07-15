#!/usr/bin/env python3
"""
清除舊的國際合作數據並重新計算
"""

import asyncio
from sqlalchemy import text
from db import get_async_db_2025

async def clear_and_recalculate():
    """清除舊數據並重新計算"""
    async for db_session in get_async_db_2025():
        try:
            print("=== 清除舊的國際合作數據 ===")
            
            # 1. 清除所有舊數據
            clear_query = text("DELETE FROM jo_meta_international_collaboration")
            await db_session.execute(clear_query)
            await db_session.commit()
            
            print("已清除所有舊的國際合作數據")
            
            # 2. 檢查特定 ISSN 的原始數據
            test_issn = "21693536"
            print(f"\n=== 檢查 ISSN {test_issn} 的原始數據 ===")
            
            # 檢查 articles 表
            articles_query = text("""
                SELECT COUNT(*) as total_articles
                FROM articles 
                WHERE source_issn = :issn
            """)
            
            result = await db_session.execute(articles_query, {'issn': test_issn})
            total_articles = result.scalar_one()
            print(f"articles 表中的總論文數: {total_articles}")
            
            # 檢查有作者國家的論文
            articles_with_countries_query = text("""
                SELECT COUNT(DISTINCT a.lens_id) as articles_with_countries
                FROM articles a
                INNER JOIN author_affiliations aa ON a.lens_id = aa.lens_id
                WHERE a.source_issn = :issn AND aa.country_code IS NOT NULL
            """)
            
            result = await db_session.execute(articles_with_countries_query, {'issn': test_issn})
            articles_with_countries = result.scalar_one()
            print(f"有作者國家的論文數: {articles_with_countries}")
            
            # 檢查所有國家代碼
            countries_query = text("""
                SELECT DISTINCT aa.country_code, COUNT(DISTINCT a.lens_id) as paper_count
                FROM articles a
                INNER JOIN author_affiliations aa ON a.lens_id = aa.lens_id
                WHERE a.source_issn = :issn AND aa.country_code IS NOT NULL
                GROUP BY aa.country_code
                ORDER BY paper_count DESC
            """)
            
            result = await db_session.execute(countries_query, {'issn': test_issn})
            countries = result.fetchall()
            
            print("\n國家代碼統計:")
            for country, count in countries:
                print(f"  {country}: {count}")
            
            # 檢查是否有 'Japan' 相關的數據
            japan_query = text("""
                SELECT a.lens_id, a.title, aa.country_code
                FROM articles a
                INNER JOIN author_affiliations aa ON a.lens_id = aa.lens_id
                WHERE a.source_issn = :issn AND aa.country_code = 'Japan'
                LIMIT 5
            """)
            
            result = await db_session.execute(japan_query, {'issn': test_issn})
            japan_articles = result.fetchall()
            
            if japan_articles:
                print("\n找到 'Japan' 相關的論文:")
                for lens_id, title, country in japan_articles:
                    print(f"  {lens_id}: {country}")
            else:
                print("\n沒有找到 'Japan' 相關的論文")
            
            # 3. 手動重新計算
            print(f"\n=== 手動重新計算 ISSN {test_issn} ===")
            manual_query = text("""
                WITH article_data AS (
                    SELECT 
                        a.lens_id,
                        array_agg(DISTINCT aa.country_code) FILTER (WHERE aa.country_code IS NOT NULL) as countries
                    FROM articles a
                    LEFT JOIN author_affiliations aa ON a.lens_id = aa.lens_id
                    WHERE a.source_issn = :issn
                    GROUP BY a.lens_id
                )
                SELECT 
                    COUNT(*) as total_papers,
                    COUNT(CASE WHEN array_length(countries, 1) > 1 THEN 1 END) as international_papers
                FROM article_data
            """)
            
            result = await db_session.execute(manual_query, {'issn': test_issn})
            manual_stats = result.fetchone()
            
            print(f"手動計算結果:")
            print(f"  總論文數: {manual_stats[0]}")
            print(f"  國際合作論文數: {manual_stats[1]}")
            print(f"  國際合作比例: {manual_stats[1]/manual_stats[0]*100:.2f}%")
            
            print(f"\n=== 現在可以重新運行計算腳本 ===")
            print("請運行: python -c \"import asyncio; from routers.year_2025.recalculate_international_collaboration_optimized import recalculate_international_collaboration_optimized; from db import get_async_db_2025; asyncio.run(recalculate_international_collaboration_optimized(next(get_async_db_2025())))\"")
            
        except Exception as e:
            print(f"操作出錯: {str(e)}")
            await db_session.rollback()
        finally:
            break

if __name__ == "__main__":
    asyncio.run(clear_and_recalculate())
