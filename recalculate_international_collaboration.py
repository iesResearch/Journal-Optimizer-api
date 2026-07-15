#!/usr/bin/env python3
"""
重新計算 jo_meta_international_collaboration 表格的數據
根據 articles 和 author_affiliations 的實際關聯來計算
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

async def recalculate_international_collaboration():
    """重新計算國際合作數據"""
    
    async for db_session in get_async_db_2025():
        try:
            logger.info("開始重新計算國際合作數據...")
            
            # 1. 獲取所有有文章的 ISSN
            logger.info("獲取所有 ISSN...")
            issn_result = await db_session.execute(
                select(ArticlesModel.source_issn)
                .distinct()
                .where(ArticlesModel.source_issn.isnot(None))
            )
            issns = [row[0] for row in issn_result.fetchall()]
            logger.info(f"找到 {len(issns)} 個 ISSN")
            
            # 2. 處理每個 ISSN
            for i, issn in enumerate(issns, 1):
                logger.info(f"處理 ISSN {issn} ({i}/{len(issns)})")
                
                try:
                    # 3. 獲取該 ISSN 的所有文章及其作者國家信息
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
                    
                    # 4. 計算統計數據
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
                    
                    # 5. 計算國際合作比例
                    international_ratio = international_papers / total_papers if total_papers > 0 else 0
                    
                    # 6. 轉換為 JSON 格式
                    country_counts_json = dict(country_paper_counts)
                    country_collaborations_json = dict(country_collaborations)
                    yearly_data_json = dict(yearly_data)
                    
                    # 7. 檢查是否已存在記錄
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
                    
                    # 每處理 100 個 ISSN 提交一次
                    if i % 100 == 0:
                        await db_session.commit()
                        logger.info(f"已處理 {i} 個 ISSN，提交事務")
                
                except Exception as e:
                    logger.error(f"處理 ISSN {issn} 時出錯: {str(e)}")
                    continue
            
            # 最終提交
            await db_session.commit()
            logger.info("重新計算完成！")
            
            # 8. 顯示統計信息
            await show_statistics(db_session)
            
        except Exception as e:
            logger.error(f"重新計算過程中出錯: {str(e)}")
            await db_session.rollback()
        finally:
            await db_session.close()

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

async def verify_calculation(issn_to_check):
    """驗證特定 ISSN 的計算結果"""
    async for db_session in get_async_db_2025():
        try:
            logger.info(f"驗證 ISSN {issn_to_check} 的計算結果...")
            
            # 手動計算
            articles_result = await db_session.execute(
                select(
                    ArticlesModel.lens_id,
                    func.array_agg(AuthorAffiliationsModel.country_code).label('countries')
                )
                .outerjoin(
                    AuthorAffiliationsModel, 
                    ArticlesModel.lens_id == AuthorAffiliationsModel.lens_id
                )
                .where(ArticlesModel.source_issn == issn_to_check)
                .group_by(ArticlesModel.lens_id)
            )
            
            articles = articles_result.fetchall()
            total_papers = len(articles)
            international_papers = sum(1 for _, countries in articles if len(set([c for c in countries if c])) > 1)
            
            # 查詢數據庫中的記錄
            db_record = await db_session.execute(
                select(JOMetaInternationalCollaborationModel)
                .where(JOMetaInternationalCollaborationModel.issn == issn_to_check)
            )
            record = db_record.scalar_one_or_none()
            
            logger.info("驗證結果:")
            logger.info(f"手動計算 - 總論文: {total_papers}, 國際合作: {international_papers}")
            if record:
                logger.info(f"數據庫記錄 - 總論文: {record.total_papers}, 國際合作: {record.international_papers}")
                logger.info(f"國家統計: {record.country_counts}")
            else:
                logger.info("數據庫中沒有找到記錄")
                
        except Exception as e:
            logger.error(f"驗證時出錯: {str(e)}")
        finally:
            await db_session.close()

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "verify" and len(sys.argv) > 2:
            # 驗證特定 ISSN
            asyncio.run(verify_calculation(sys.argv[2]))
        else:
            print("用法: python recalculate_international_collaboration.py [verify <issn>]")
    else:
        # 重新計算所有數據
        asyncio.run(recalculate_international_collaboration())
