#!/usr/bin/env python3
"""
增量重新計算 jo_meta_international_collaboration 表格的數據
支持在 articles 數據不完整時進行部分計算，後續可以補足
"""

import asyncio
import json
import logging
from collections import defaultdict
from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from db import get_async_db_2025
from models.year_2025.articles import ArticlesModel
from models.year_2025.author_affiliations import AuthorAffiliationsModel
from models.year_2025.jo_meta_international_collaboration import JOMetaInternationalCollaborationModel

# 設置日誌
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def recalculate_international_collaboration_incremental(force_update=False):
    """
    增量重新計算國際合作數據
    
    Args:
        force_update: 是否強制更新所有記錄（即使已存在）
    """
    
    async for db_session in get_async_db_2025():
        try:
            logger.info("開始增量重新計算國際合作數據...")
            
            # 1. 獲取所有有文章的 ISSN
            logger.info("獲取所有 ISSN...")
            issn_result = await db_session.execute(
                select(ArticlesModel.source_issn)
                .distinct()
                .where(ArticlesModel.source_issn.isnot(None))
            )
            issns = [row[0] for row in issn_result.fetchall()]
            logger.info(f"找到 {len(issns)} 個 ISSN")
            
            # 2. 獲取已存在的記錄
            existing_records = await db_session.execute(
                select(JOMetaInternationalCollaborationModel.issn)
            )
            existing_issns = {row[0] for row in existing_records.fetchall()}
            logger.info(f"已存在 {len(existing_issns)} 個記錄")
            
            # 3. 決定需要處理的 ISSN
            if force_update:
                issns_to_process = issns
                logger.info("強制更新模式：將處理所有 ISSN")
            else:
                # 只處理新的 ISSN 或需要更新的 ISSN
                issns_to_process = [issn for issn in issns if issn not in existing_issns]
                logger.info(f"增量模式：將處理 {len(issns_to_process)} 個新 ISSN")
            
            # 4. 處理每個 ISSN
            processed_count = 0
            for i, issn in enumerate(issns_to_process, 1):
                logger.info(f"處理 ISSN {issn} ({i}/{len(issns_to_process)})")
                
                try:
                    # 5. 獲取該 ISSN 的所有文章及其作者國家信息
                    articles_with_countries = await db_session.execute(
                        select(
                            ArticlesModel.lens_id,
                            ArticlesModel.title,
                            ArticlesModel.year_published,
                            func.array_agg(AuthorAffiliationsModel.country_code).label('countries')
                        )
                        .outerjoin(
                            AuthorAffiliationsModel, 
                            ArticlesModel.lens_id == AuthorAffiliationsModel.lens_id
                        )
                        .where(ArticlesModel.source_issn == issn)
                        .group_by(
                            ArticlesModel.lens_id, 
                            ArticlesModel.title, 
                            ArticlesModel.year_published
                        )
                    )
                    
                    articles_data = articles_with_countries.fetchall()
                    
                    # 6. 計算統計數據
                    total_papers = len(articles_data)
                    international_papers = 0
                    country_paper_counts = defaultdict(int)
                    country_collaborations = defaultdict(int)
                    yearly_data = defaultdict(lambda: {"total_papers": 0, "international_papers": 0})
                    
                    for article in articles_data:
                        lens_id, title, year, countries = article
                        
                        # 過濾掉 None 值並去重
                        if countries:
                            countries = list(set([c for c in countries if c]))
                        else:
                            countries = []
                        
                        # 統計國家論文數量
                        for country in countries:
                            country_paper_counts[country] += 1
                        
                        # 判斷是否為國際合作
                        if len(countries) > 1:
                            international_papers += 1
                            
                            # 統計國際合作中的國家
                            for country in countries:
                                country_collaborations[country] += 1
                        
                        # 按年份統計
                        if year:
                            yearly_data[str(year)]["total_papers"] += 1
                            if len(countries) > 1:
                                yearly_data[str(year)]["international_papers"] += 1
                    
                    # 7. 計算國際合作比例
                    international_ratio = international_papers / total_papers if total_papers > 0 else 0
                    
                    # 8. 轉換為 JSON 格式
                    country_counts_json = dict(country_paper_counts)
                    country_collaborations_json = dict(country_collaborations)
                    yearly_data_json = dict(yearly_data)
                    
                    # 9. 檢查是否已存在記錄
                    existing_record = await db_session.execute(
                        select(JOMetaInternationalCollaborationModel)
                        .where(JOMetaInternationalCollaborationModel.issn == issn)
                    )
                    existing = existing_record.scalar_one_or_none()
                    
                    if existing:
                        # 更新現有記錄
                        existing.total_papers = total_papers
                        existing.international_papers = international_papers
                        existing.international_ratio = international_ratio
                        existing.country_collaborations = country_collaborations_json
                        existing.yearly_data = yearly_data_json
                        existing.country_counts = country_counts_json
                        logger.info(f"更新 ISSN {issn}: 總論文={total_papers}, 國際合作={international_papers}")
                    else:
                        # 創建新記錄
                        new_record = JOMetaInternationalCollaborationModel(
                            issn=issn,
                            total_papers=total_papers,
                            international_papers=international_papers,
                            international_ratio=international_ratio,
                            country_collaborations=country_collaborations_json,
                            yearly_data=yearly_data_json,
                            country_counts=country_counts_json
                        )
                        db_session.add(new_record)
                        logger.info(f"創建 ISSN {issn}: 總論文={total_papers}, 國際合作={international_papers}")
                    
                    processed_count += 1
                    
                    # 每處理 100 個 ISSN 提交一次
                    if processed_count % 100 == 0:
                        await db_session.commit()
                        logger.info(f"已處理 {processed_count} 個 ISSN，提交事務")
                
                except Exception as e:
                    logger.error(f"處理 ISSN {issn} 時出錯: {str(e)}")
                    continue
            
            # 最終提交
            await db_session.commit()
            logger.info(f"增量重新計算完成！處理了 {processed_count} 個 ISSN")
            
            # 10. 顯示統計信息
            await show_statistics(db_session)
            
        except Exception as e:
            logger.error(f"重新計算過程中出錯: {str(e)}")
            await db_session.rollback()
        finally:
            await db_session.close()

async def update_existing_records():
    """
    更新已存在的記錄（用於 articles 100% 後補足數據）
    """
    logger.info("開始更新已存在的記錄...")
    await recalculate_international_collaboration_incremental(force_update=True)

async def show_statistics(db_session):
    """顯示統計信息"""
    logger.info("顯示統計信息...")
    
    # 總記錄數
    total_records = await db_session.execute(
        select(func.count(JOMetaInternationalCollaborationModel.issn))
    )
    total_count = total_records.scalar_one()
    
    # 有國際合作的期刊數
    international_journals = await db_session.execute(
        select(func.count(JOMetaInternationalCollaborationModel.issn))
        .where(JOMetaInternationalCollaborationModel.international_papers > 0)
    )
    international_count = international_journals.scalar_one()
    
    # 總論文數
    total_papers = await db_session.execute(
        select(func.sum(JOMetaInternationalCollaborationModel.total_papers))
    )
    total_papers_count = total_papers.scalar_one() or 0
    
    # 總國際合作論文數
    total_international = await db_session.execute(
        select(func.sum(JOMetaInternationalCollaborationModel.international_papers))
    )
    total_international_count = total_international.scalar_one() or 0
    
    logger.info("=" * 50)
    logger.info("統計摘要:")
    logger.info(f"總期刊數: {total_count}")
    logger.info(f"有國際合作的期刊數: {international_count}")
    logger.info(f"總論文數: {total_papers_count}")
    logger.info(f"總國際合作論文數: {total_international_count}")
    logger.info(f"國際合作比例: {(total_international_count/total_papers_count*100):.2f}%" if total_papers_count > 0 else "0%")
    logger.info("=" * 50)

async def check_data_completeness():
    """
    檢查數據完整性
    """
    async for db_session in get_async_db_2025():
        try:
            logger.info("檢查數據完整性...")
            
            # 獲取所有有文章的 ISSN
            all_issns = await db_session.execute(
                select(ArticlesModel.source_issn)
                .distinct()
                .where(ArticlesModel.source_issn.isnot(None))
            )
            all_issns_set = {row[0] for row in all_issns.fetchall()}
            
            # 獲取已計算的 ISSN
            calculated_issns = await db_session.execute(
                select(JOMetaInternationalCollaborationModel.issn)
            )
            calculated_issns_set = {row[0] for row in calculated_issns.fetchall()}
            
            # 計算缺失的 ISSN
            missing_issns = all_issns_set - calculated_issns_set
            
            logger.info(f"總 ISSN 數: {len(all_issns_set)}")
            logger.info(f"已計算 ISSN 數: {len(calculated_issns_set)}")
            logger.info(f"缺失 ISSN 數: {len(missing_issns)}")
            
            if missing_issns:
                logger.info(f"缺失的 ISSN: {list(missing_issns)[:10]}...")  # 只顯示前10個
                return False
            else:
                logger.info("✅ 數據完整！")
                return True
                
        except Exception as e:
            logger.error(f"檢查數據完整性時出錯: {str(e)}")
            return False
        finally:
            await db_session.close()

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "incremental":
            # 增量更新（只處理新的 ISSN）
            asyncio.run(recalculate_international_collaboration_incremental(force_update=False))
        elif sys.argv[1] == "update":
            # 更新所有記錄（articles 100% 後）
            asyncio.run(update_existing_records())
        elif sys.argv[1] == "check":
            # 檢查數據完整性
            asyncio.run(check_data_completeness())
        else:
            print("用法:")
            print("  python recalculate_international_collaboration_incremental.py incremental  # 增量更新")
            print("  python recalculate_international_collaboration_incremental.py update       # 更新所有記錄")
            print("  python recalculate_international_collaboration_incremental.py check        # 檢查數據完整性")
    else:
        # 默認增量更新
        asyncio.run(recalculate_international_collaboration_incremental(force_update=False))
