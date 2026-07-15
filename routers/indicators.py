# from fastapi import APIRouter, Depends, HTTPException, status,Query
# from db import get_async_db
# from sqlalchemy.ext.asyncio import AsyncSession
# from sqlalchemy.future import select
# from models.jo_lens_count import JOMetaLensCountModel
# from models.jo_meta import JOMetaModel
# from models.jo_topic import JOMetaTopicModel
# from models.jo_publiched_year import JOMetaPublishedYearModel
# from models.jo_citations_count import JOMetaCitationsCountModel
# from models.jo_country import JOMetaCountryModel
# from models.jo_int_stats import JOMetaInternationalStatsModel
# from models.jo_int_total import JOMetaInternationalTotalModel
# from models.jo_open_access import JOMetaOpenAccessModel
# from models.jo_external_link import JOMetaExternalLinkModel
# from models.jo_all_excel import JOAllExcelDataModel
# from models.jo_is_open_access import JOMetaIsOpenAccessModel
# from models.jo_springer_excel import JOSpringerExcelDataModel
# from models.jo_int_year_stats import JOMetaInternationalYearStatsModel
# from models.jo_warning_journal import JOMetaWarniongJournalModel
# from sqlalchemy import desc,asc,func,distinct,text,and_,or_
# from schemas.indicators import FilterInSchema
# from collections import Counter
# from collections import defaultdict
# import logging
# import re
# import aiocache
# from decimal import Decimal
# router = APIRouter()


# @router.get("/lens_count/{issn}", tags=["ISSN"])
# async def get_lens_count(issn: str, db_session: AsyncSession = Depends(get_async_db)):
#     # 根据传入的 ISSN 查询 JOMetaLensCountModel 数据
#     stmt = select(JOMetaLensCountModel).filter(JOMetaLensCountModel.issn == issn)
#     result = await db_session.execute(stmt)
#     lens_count_model = result.scalar_one_or_none()

#     if lens_count_model:
#         return {
#             "issn": lens_count_model.issn,
#             "lens_count": lens_count_model.lens_count
#         }
#     else:
#         return {"message": f"JOMetaLensCountModel not found for ISSN: {issn}"}
    
# @router.get("/citations_count/{issn}", tags=["ISSN"])
# async def get_citations_count(issn: str, db_session: AsyncSession = Depends(get_async_db)):
#     # 根据传入的 ISSN 查询 JOMetaLensCountModel 数据
#     stmt = select(JOMetaCitationsCountModel).filter(JOMetaCitationsCountModel.issn == issn)
#     result = await db_session.execute(stmt)
#     citations_model = result.scalar_one_or_none()

#     if citations_model:
#         return {
#             "issn": citations_model.issn,
#             "total_scholarly_citations_count": citations_model.total_scholarly_citations_count,
#             "count_issn": citations_model.count_issn,
#             "average_scholarly_citations_count": citations_model.average_scholarly_citations_count
#         }
#     else:
#         return {"message": f"JOMetaCitationsCountModel not found for ISSN: {issn}"}
    
# # @router.get("/topics_count/{issn}", tags=["ISSN"])
# # async def get_topics_count(issn: str, db_session: AsyncSession = Depends(get_async_db)):
# #     # 根据传入的 ISSN 查询 JOMetaLensCountModel 数据
# #     # 根据传入的 ISSN 查询 JOMetaLensCountModel 数据，并按 count_topic 列的值从高到低进行排序
# #     stmt = select(JOMetaTopicModel).filter(JOMetaTopicModel.issn == issn).order_by(desc(JOMetaTopicModel.count_topic)).limit(20)
# #     result = await db_session.execute(stmt)
# #     topics_model_list = result.scalars().all()

# #     if topics_model_list:
# #         response_data = []
# #         for topics_model in topics_model_list:
# #             print(topics_model.__dict__)
# #             response_data.append({
# #                 "id": topics_model.id,
# #                 "issn": topics_model.issn,
# #                 "fields_of_study": topics_model.fields_of_study,
# #                 "count_topic": topics_model.count_topic
# #             })
# #         return response_data
# #     else:
# #         return {"message": f"JOMetaTopicModel not found for ISSN: {issn}"}
    

# @router.get("/published_year/{issn}", tags=["ISSN"])
# async def get_published_year(issn: str, db_session: AsyncSession = Depends(get_async_db)):
#     # 根据传入的 ISSN 查询 JOMetaLensCountModel 数据
#     # 根据传入的 ISSN 查询 JOMetaLensCountModel 数据，并按 count_topic 列的值从高到低进行排序
#     stmt = select(JOMetaPublishedYearModel).filter(JOMetaPublishedYearModel.issn == issn).order_by(asc(JOMetaPublishedYearModel.year_published))
#     result = await db_session.execute(stmt)
#     published_year_model_list = result.scalars().all()

#     if published_year_model_list:
#         response_data = []
#         for published_year_model in published_year_model_list:
#             print(published_year_model.__dict__)
#             response_data.append({
#                 "id": published_year_model.id,
#                 "issn": published_year_model.issn,
#                 "year_published": published_year_model.year_published,
#                 "publication_count": published_year_model.publication_count
#             })
#         return response_data
#     else:
#         return {"message": f"JOMetaPublishedYearModel not found for ISSN: {issn}"}
    
# @router.get("/open_access/{issn}", tags=["ISSN"])
# async def get_open_access(issn: str, db_session: AsyncSession = Depends(get_async_db)):
#     # 根据传入的 ISSN 查询 JOMetaLensCountModel 数据
#     # 根据传入的 ISSN 查询 JOMetaLensCountModel 数据，并按 count_topic 列的值从高到低进行排序
#     stmt = select(JOMetaOpenAccessModel).filter(JOMetaOpenAccessModel.issn == issn)
#     result = await db_session.execute(stmt)
#     op_model_list = result.scalars().all()

#     if op_model_list:
#         response_data = []
#         for op_model in op_model_list:
#             if op_model.colour is not None or op_model.license is not None:
#                 print(op_model.__dict__)
#                 response_data.append({
#                     "id": op_model.id,
#                     "issn": op_model.issn,
#                     "lens_id": op_model.lens_id,
#                     "colour": op_model.colour,
#                     "license": op_model.license
#                 })
#         return response_data
#     else:
#         return {"message": f"JOMetaOpenAccessModel not found for ISSN: {issn}"}
    
# # @router.get("/country_list/{issn}", tags=["ISSN"])
# # async def get_open_access(issn: str, db_session: AsyncSession = Depends(get_async_db)):
# #     # 根据传入的 ISSN 查询 JOMetaLensCountModel 数据
# #     # 根据传入的 ISSN 查询 JOMetaLensCountModel 数据，并按 count_topic 列的值从高到低进行排序
# #     stmt = select(JOMetaCountryModel).filter(JOMetaCountryModel.issn == issn)
# #     result = await db_session.execute(stmt)
# #     country_model_list = result.scalars().all()

# #     if country_model_list:
# #         response_data = []
# #         for country_model in country_model_list:
# #             print(country_model.__dict__)
# #             response_data.append({
# #                 "id": country_model.id,
# #                 "issn": country_model.issn,
# #                 "lens_id": country_model.lens_id,
# #                 "affiliations_country": country_model.affiliations_country,
# #                 "authors_name": country_model.authors_name
# #             })
# #         return response_data
# #     else:
# #         return {"message": f"JOMetaOpenAccessModel not found for ISSN: {issn}"}
    
# # @router.get("/international/{issn}", tags=["ISSN"])
# # async def get_international(issn: str, db_session: AsyncSession = Depends(get_async_db)):
# #     # 查询 JOMetaInternationalStatsModel 表中的数据
# #     stats_query = await db_session.execute(
# #         select(JOMetaInternationalStatsModel).filter(JOMetaInternationalStatsModel.issn == issn)
# #     )
# #     stats = stats_query.scalars().all()

# #     # 查询 JOMetaInternationalTotalModel 表中的数据
# #     total_query = await db_session.execute(
# #         select(JOMetaInternationalTotalModel).filter(JOMetaInternationalTotalModel.issn == issn)
# #     )
# #     total = total_query.scalars().first()

# #     # 构造返回结果
# #     result = {
# #         "stats": [],
# #         "total": {
# #             "issn": total.issn,
# #             "international_collaboration_total": total.international_collaboration_total
# #         }
# #     }

# #     for stat in stats:
# #         result["stats"].append({
# #             "id": stat.id,
# #             "issn": stat.issn,
# #             "affiliations_country": stat.affiliations_country,
# #             "country_count": stat.country_count,
# #             "country_percentage": float(stat.country_percentage)
# #         })

# #     return result

# @router.get("/is_open_access/{issn}", tags=["ISSN"])
# async def get_international(issn: str, db_session: AsyncSession = Depends(get_async_db)):
#     # 查询 JOMetaInternationalStatsModel 表中的数据
#     stats_query = await db_session.execute(
#         select(JOMetaModel).filter(JOMetaModel.issn == issn)
#     )
#     ioa_model_list = stats_query.scalars().all()

#     if ioa_model_list:
#         response_data = []
#         for ioa_model in ioa_model_list:
#                 response_data.append({
#                     "issn": ioa_model.issn,
#                     "lens_id": ioa_model.lens_id,
#                     "is_open_access": ioa_model.is_open_access,
#                 })
#         return response_data
#     else:
#         return {"message": f"JOMetaModel not found for ISSN: {issn}"}
    
# @router.get("/get_external/{issn}", tags=["ISSN"])
# async def get_external_link(issn: str, db_session: AsyncSession = Depends(get_async_db)):
#     # 查询 JOMetaInternationalStatsModel 表中的数据
#     stats_query = await db_session.execute(
#         select(JOMetaExternalLinkModel).filter(JOMetaExternalLinkModel.issn == issn)
#     )
#     link_list = stats_query.scalars().all()

#     if link_list:
#         response_data = []
#         for ex_link in link_list:
#                 response_data.append({
#                     "source_id": ex_link.sourceid,
#                     "issn": ex_link.issn,
#                     "homepage": ex_link.homepage,
#                     "romeo_link": ex_link.romeo_link,
#                     "doaj_link": ex_link.doaj_link,
#                 })
#         return response_data
#     else:
#         return {"message": f"JOMetaExternalLinkModel not found for ISSN: {issn}"}
    

# @router.get("/get_all_excel/{issn}", tags=["ISSN"])
# async def get_all_excel(issn: str, db_session: AsyncSession = Depends(get_async_db)):
#     # 查询 JOMetaInternationalStatsModel 表中的数据
#     stats_query = await db_session.execute(
#         select(JOAllExcelDataModel).filter(JOAllExcelDataModel.issn == issn)
#     )
#     link_list = stats_query.scalars().all()

#     if link_list:
#         response_data = []
#         for ex_link in link_list:
#                 response_data.append({
#                     "id": ex_link.id,
#                     "jo_rank": ex_link.jo_rank,
#                     "title": ex_link.title,
#                     "jo_type": ex_link.jo_type,
#                     "issn": ex_link.issn,
#                     "issn2": ex_link.issn2,
#                     "fix_issn": ex_link.fix_issn,
#                     "sjr": ex_link.sjr,
#                     "sjr_best_quartile": ex_link.sjr_best_quartile,
#                     "country": ex_link.country,
#                     "region": ex_link.region,
#                     "publisher": ex_link.publisher,
#                     "coverage": ex_link.coverage,
#                     "categories": ex_link.categories,
#                     "areas": ex_link.areas,
#                 })
#         return response_data
#     else:
#         return {"message": f"JOAllExcelDataModel not found for ISSN: {issn}"}
    

# # https://jo.igroupnet.com/jnlv2/listfilter/publisher
# @router.get("/listfilter/publisher", tags=["JO"])
# async def get_publisher(db_session: AsyncSession = Depends(get_async_db)):
#         # 取得 sjr_best_quartile 的所有種類
#     sjr_best_quartiles = await db_session.execute(
#         select(JOAllExcelDataModel.sjr_best_quartile)
#         .distinct()
#         .where(JOAllExcelDataModel.sjr_best_quartile.isnot(None))
#     )
#     sjr_best_quartiles = [row[0] for row in sjr_best_quartiles.unique().all() if row[0] != "-"]
#     sjr_best_quartiles.sort(key=lambda x: int(x[1]))
#     # 取得 categories 的所有種類及數量，按照數量排序
#     category_counts = await db_session.execute(
#         select(
#             func.regexp_replace(JOAllExcelDataModel.categories, r"\s*\(.*?\)", "").label("category"),
#             func.count().label("count")
#         )
#         .where(JOAllExcelDataModel.categories.isnot(None))
#         .group_by("category")
#         .order_by(func.count().desc())
#     )
#     categories = [
#         {"topic": row.category, "count": row.count}
#         for row in category_counts.unique().all()
#     ]


#     # 取得 publisher 的所有種類及數量
#     publisher_counts = await db_session.execute(
#         select(JOAllExcelDataModel.publisher, func.count(JOAllExcelDataModel.publisher))
#         .group_by(JOAllExcelDataModel.publisher)
#         .where(JOAllExcelDataModel.publisher.isnot(None))
#     )
#     publishers = [
#         {"Publisher": row[0], "count": row[1]}
#         for row in publisher_counts.unique().all()
#     ]
#     return {
#         "SJR": sjr_best_quartiles,
#         "category": categories,
#         "publisher": publishers,
#     }


# # @router.post("/listpost/{param}", tags=["JO_2024_Indicators"])
# # @log_api_call_decorator()
# # async def get_listpost(
# #     request: Request,
# #     param: str = Path(..., description="Search parameter"),
# #     filter_in: FilterInSchema = Body(...),
# #     list_post_request: ListPostRequest = Body(...),
# #     db_session: AsyncSession = Depends(get_async_db)
# # ):
# #     try:
# #         logging.info(f"Received request - param: {param}, filter_in: {filter_in}, list_post_request: {list_post_request}")
        
# #         base_query = select(
# #             JOAllExcelDataModel, 
# #             JOMetaInternationalCollaborationRateModel.international_ratio, 
# #             JOMetaAPCModel
# #         ).outerjoin(
# #             JOMetaInternationalCollaborationRateModel,
# #             JOAllExcelDataModel.fix_issn == JOMetaInternationalCollaborationRateModel.issn
# #         ).outerjoin(
# #             JOMetaAPCModel,
# #             JOAllExcelDataModel.fix_issn == JOMetaAPCModel.issn
# #         )

# #         try:
# #             filter_conditions = apply_filters(filter_in, list_post_request)
# #         except Exception as e:
# #             logging.error(f"Error in apply_filters: {str(e)}")
# #             raise HTTPException(status_code=500, detail=f"Error in applying filters: {str(e)}")

        
# #         if param != '*':
# #             param_condition = apply_param_filter(param)
# #             filter_conditions.append(param_condition)

# #         if filter_conditions:
# #             base_query = base_query.filter(and_(*filter_conditions))

# #         # 獲取總計數
# #         total_count_result = await db_session.execute(
# #             select(func.count()).select_from(base_query.subquery())
# #         )
# #         total_count = total_count_result.scalar_one()

# #         # 分頁
# #         offset = (list_post_request.page - 1) * list_post_request.num
# #         order_by = getattr(JOAllExcelDataModel, list_post_request.op.value) if list_post_request.op.value in ["title", "issn"] else JOAllExcelDataModel.title
# #         sort_order = desc if list_post_request.sort == SortOrder.desc else asc
# #         paginated_query = base_query.order_by(sort_order(order_by)).offset(offset).limit(list_post_request.num)

# #         record_result = await db_session.execute(paginated_query)

# #         record_list = []
# #         publishers = Counter()
# #         categories = Counter()
# #         all_fields_of_study = Counter()
# #         all_languages = Counter()

# #         for journal, international_ratio, apc in record_result:
# #             publishers[journal.publisher] += 1
# #             journal_categories = [cat.split('(')[0].strip() for cat in journal.categories.split(';')]
# #             categories.update(journal_categories)
# #             all_languages.update(journal.languages)

# #             # 獲取警告信息
# #             warning_result = await db_session.execute(
# #                 select(JOMetaWarniongJournalModel)
# #                 .filter(func.lower(JOMetaWarniongJournalModel.journal_title) == journal.title.lower())
# #             )
# #             warning_content = warning_result.scalars().all() or None

# #             # 獲取研究領域
# #             fields_of_study_result = await db_session.execute(
# #                 select(JOMetaFieldOfStudyModel.fields_of_study)
# #                 .filter(JOMetaFieldOfStudyModel.issn == journal.fix_issn)
# #             )
# #             fields_of_study = fields_of_study_result.scalars().all()
            
# #             journal_fields = []
# #             for field_list in fields_of_study:
# #                 if isinstance(field_list, str):
# #                     field_list = json.loads(field_list)
# #                 journal_fields.extend(field_list)

# #             field_counter = Counter(journal_fields)
# #             all_fields_of_study.update(field_counter)
# #             total_count_fields = sum(field_counter.values())

# #             journal_fields_of_study = [
# #                 {
# #                     "topic": topic,
# #                     "count": count,
# #                     "percentage": round(count / total_count_fields, 4) if total_count_fields > 0 else 0
# #                 }
# #                 for topic, count in field_counter.items()
# #             ]
# #             journal_fields_of_study.sort(key=lambda x: x['count'], reverse=True)
# #             top_20_fields_of_study = journal_fields_of_study[:20]

#             # record = {
#             #     "Title": journal.title,
#             #     "Issn1": journal.fix_issn,
#             #     "SJR_Best_Quartile": journal.sjr_best_quartile,
#             #     "Categories": journal.categories,  # 保持原始格式
#             #     "Publisher": journal.publisher,
#             #     "openaccess": journal.is_open_access,
#             #     "InternationalCollaboration": international_ratio,
#             #     'sum_article': journal.sum_article,
#             #     'sum_cited': journal.sum_cited,
#             #     "CitationMean": journal.citation_count_mean,
#             #     "FieldOfStudy": top_20_fields_of_study,
#             #     "warning": warning_content,
#             #     "languages": journal.languages,
#             #     "APC": {
#             #         "USD": apc.fee_usd if apc else None,
#             #         "EUR": apc.fee_eur if apc else None,
#             #         "GBP": apc.fee_gbp if apc else None,
#             #     },
#             # }
# #             record_list.append(record)

# #         # 獲取所有 categories（不受分頁影響）
# #         all_categories_query = select(JOAllExcelDataModel.categories)
# #         all_categories_result = await db_session.execute(all_categories_query)
# #         all_categories = all_categories_result.scalars().all()

# #         # 統計所有 categories
# #         for cats in all_categories:
# #             categories.update([cat.split('(')[0].strip() for cat in cats.split(';')])

#         # response = {
#         #     "record": record_list,
#         #     "publishers": [{"publisher": p, "count": c} for p, c in publishers.most_common()],
#         #     "categories": [{"category": c, "count": n} for c, n in categories.most_common()],
#         #     "totalNumber": total_count,
#         #     "totalNumber2": total_count,
#         #     "topFieldsOfStudy": [{"field": f, "count": c} for f, c in all_fields_of_study.most_common(5)],
#         #     "topLanguages": [{"language": l, "count": c} for l, c in all_languages.most_common(5)]
#         # }

# #         return response

# #     except Exception as e:
# #         logging.exception("An error occurred: %s", str(e))
# #         raise HTTPException(status_code=500, detail="Internal server error")
# # https://jo.igroupnet.com/jnlv2/listpost/name?num=10&page=1&sort=asc&op=title
# @router.post("/listpost/{param}", tags=["JO"])
# async def get_listpost(param: str,
#                         filter_in:FilterInSchema,
#                        num: int = Query(10, ge=1, le=100, description="Number of posts per page"),
#                        page: int = Query(1, ge=1, description="Page number"),
#                         sort: str = Query("asc", enum=["asc", "desc"], description="Sort order"),
#                         op: str = Query("issn", enum=["title", "issn"], description="Sort by"),
#                         feeMin: float = Query(None, description="Minimum fee"),
#                         feeMax: float = Query(None, description="Maximum fee"),
#                         db_session: AsyncSession = Depends(get_async_db)):
#     try:
#         offset = (page - 1) * num
#         order_by = getattr(JOAllExcelDataModel, op) if op in ["title", "issn"] else JOAllExcelDataModel.title
#         filter_by = "fix_issn" if op == "issn" else "title"
#         param_confition = (
#             func.lower(getattr(JOAllExcelDataModel, filter_by)).ilike(f"%{param.lower()}%")
#             if param != "*"
#             else True
#         )
#         sort_order = desc if sort == "desc" else asc
#         total_number_query = (
#             select(func.count().label("totalNumber"),
#                 JOAllExcelDataModel.publisher,
#                 JOAllExcelDataModel.categories,
#                 # func.regexp_replace(JOAllExcelDataModel.categories, r"\s*\(.*?\)", "").label("categories"),
#                 )
#             .select_from(JOAllExcelDataModel)
#             .filter(param_confition,
#                 or_(
#                 feeMin is None,
#                 JOAllExcelDataModel.usd_fee.between(feeMin, feeMax)
#             )
#             )
#             .group_by(JOAllExcelDataModel.publisher, JOAllExcelDataModel.categories)
#         )
#         all_query = (
#         select(JOAllExcelDataModel)
#         .filter(param_confition,
#                 or_(
#             feeMin is None,
#             feeMax is None,
#             JOAllExcelDataModel.usd_fee.between(feeMin, feeMax)
#         )
#                 )
#         .distinct(JOAllExcelDataModel.title)
#         .order_by(JOAllExcelDataModel.title)
#         )
#         query = all_query.offset(offset).limit(num)
#         sjr_filter = None
#         category_filter = None
#         publisher_filter = None
#         if filter_in.sjr:
#             sjr_values = filter_in.sjr.split("|")
#             sjr_filter = [value.strip() for value in sjr_values if value.strip()]
#             total_number_query = total_number_query.filter(JOAllExcelDataModel.sjr_best_quartile.in_(sjr_filter))
#             all_query = all_query.filter(JOAllExcelDataModel.sjr_best_quartile.in_(sjr_filter))
#             query = query.filter(JOAllExcelDataModel.sjr_best_quartile.in_(sjr_filter))
#         if filter_in.category:
#             category_values = filter_in.category.split("|")
#             category_filter = [value.strip() for value in category_values if value.strip()]
#             for category in category_filter:
#                 # total_number_query = total_number_query.filter(JOAllExcelDataModel.categories== category)
#                 total_number_query = total_number_query.filter(JOAllExcelDataModel.categories.ilike(f"%{category}%"))
#                 all_query = all_query.filter(JOAllExcelDataModel.categories.ilike(f"%{category}%"))
#                 query = query.filter(JOAllExcelDataModel.categories.ilike(f"%{category}%"))
#         if filter_in.open_access and filter_in.open_access != "Y|N":
#             is_open_access = True if filter_in.open_access == "Y" else False
#             total_number_query = total_number_query.filter(JOAllExcelDataModel.is_open_access == is_open_access)
#             all_query = all_query.filter(JOAllExcelDataModel.is_open_access == is_open_access)
#             query = query.filter(JOAllExcelDataModel.is_open_access == is_open_access)
#         if filter_in.publisher:
#             publisher_values = filter_in.publisher.split("|")
#             publisher_filter = [value.strip() for value in publisher_values if value.strip()]
#             for publisher in publisher_filter:
#                 # total_number_query = total_number_query.filter(JOAllExcelDataModel.publisher== publisher)
#                 total_number_query = total_number_query.filter(JOAllExcelDataModel.publisher.ilike(f"%{publisher}%"))
#                 all_query = all_query.filter(JOAllExcelDataModel.publisher.ilike(f"%{publisher}%"))
#                 query = query.filter(JOAllExcelDataModel.publisher.ilike(f"%{publisher}%"))
#         logging.info("Total Number Query SQL: %s", str(total_number_query))
#         total_number_result = await db_session.execute(total_number_query)
#         total_number_rows = total_number_result.fetchall()
#         logging.info("Total Number Rows: %s", total_number_rows)
#         # 
#         all_result = await db_session.execute(all_query)
#         all_result_rows = all_result.fetchall()
#         # 
#         result = await db_session.execute(query)
#         result_rows = result.fetchall()
#         publishers_counter = Counter([row[1] for row in total_number_rows])
#         publishers = [{"publisher": publisher, "count": count} for publisher, count in publishers_counter.items()]
#         categories_counter = Counter()

#         for row in total_number_rows:
#             categories_str = row[2]
#             individual_categories = re.split(r"\s*;\s*", categories_str)
            
#             # 移除 Quartile 部分
#             individual_categories = [re.sub(r'\s*\(.*?\)\s*', '', category) for category in individual_categories]
            
#             categories_counter.update(individual_categories)

#         categories = [{"category": category, "count": count} for category, count in categories_counter.items()]

#         # categories_counter = Counter([row[2] for row in total_number_rows])
#         # categories = [{"category": row[2], "count": categories_counter[row[2]]} for row in total_number_rows]

#         record_list = []
#         # 取得 publisher 的所有種類及數量
#         fee_list = []

#         for row in all_result_rows:
#             all_excel_data = row[0]
#             if all_excel_data.usd_fee:
#                 fee_list.append(all_excel_data.usd_fee)
#         fee_max = max(map(float,fee_list)) if fee_list else None
#         fee_min = min(map(float,fee_list)) if fee_list else None
#         for row in result_rows:
#             # print('row = ',row)
#             all_excel_data = row[0]  # 第一个元素是 JOAllExcelDataModel 对象

#             # 根据 all_excel_data.fix_issn 查询其他模型
#             citations_count_result  = await db_session.execute(
#                 select(JOMetaCitationsCountModel)
#                 .filter(JOMetaCitationsCountModel.issn == all_excel_data.fix_issn) 
#             )
#             citations_count = citations_count_result.first()
#             if not citations_count and all_excel_data.issn2 is not None:
#                 citations_count_result2 = await db_session.execute(
#                     select(JOMetaCitationsCountModel)
#                     .filter(JOMetaCitationsCountModel.issn == all_excel_data.issn2)
#                 )
#                 citations_count = citations_count_result2.first()
#             is_open_access = (
#             await db_session.scalar(
#                 select(JOMetaIsOpenAccessModel.is_open_access)
#                 .filter(JOMetaIsOpenAccessModel.issn == all_excel_data.fix_issn)
#             )  
#             )
#             total_query = await db_session.execute(
#                 select(JOMetaInternationalTotalModel).filter(JOMetaInternationalTotalModel.issn ==  all_excel_data.fix_issn)
#             )
#             total = total_query.scalars().first()
#             topics = await db_session.execute(
#                 select(JOMetaTopicModel.fields_of_study,JOMetaTopicModel.count_topic)
#                 .filter(JOMetaTopicModel.issn == all_excel_data.fix_issn)
#             )
#             topics = topics.fetchall()
#             # 统计每个 fields_of_study 出现的次数
#             field_of_study_counts = Counter({topic[0]: topic[1] for topic in topics})
#             top_five_topics = field_of_study_counts.most_common(5)
#             # 取出前五个 count_topic 对应的 fields_of_study
#             field_of_study_list = [topic[0] for topic in top_five_topics]
#             # 获取 JOAllExcelDataModel 的数据
#             InternationalCollaboration = None
#             if citations_count:
#                 first_citation_count = citations_count[0]
#                 sum_article = first_citation_count.count_issn
#                 sum_cited = first_citation_count.total_scholarly_citations_count
#                 citation_count_mean = first_citation_count.average_scholarly_citations_count
#             else:
#             # 处理缺失情况
#                 first_citation_count = 'null'
#                 sum_article = 'null'
#                 sum_cited = 'null'
#                 InternationalCollaboration = 'null'
#                 citation_count_mean = 'null'
#             if total and sum_article!= 'null':
#                 InternationalCollaboration = total.international_collaboration_total / sum_article
#             stmt = select(JOMetaWarniongJournalModel).filter(func.lower(JOMetaWarniongJournalModel.journal_title) == all_excel_data.title.lower())
#             warning_result = await db_session.execute(stmt)
#             warning_model_list = warning_result.scalars().all()
#             if warning_model_list:
#                 warning_content = warning_model_list
#             else:
#                 warning_content = None
#             record = {
#             "Title": all_excel_data.title,
#             "Issn1": all_excel_data.fix_issn,
#             "SJR_Best_Quartile": all_excel_data.sjr_best_quartile,
#             "Categories": all_excel_data.categories,
#             "Publisher": all_excel_data.publisher,
#             "openaccess": is_open_access,
#             "InternationalCollaboration": InternationalCollaboration,
#             'sum_article': sum_article,
#             'sum_cited': sum_cited,
#             "CitationMean": citation_count_mean,
#             "FieldOfStudy": field_of_study_list,
#             "warning": warning_content,
#         }

#             record_list.append(record)
#         if len(record_list)==0:
#             raise HTTPException(
#                 status_code=status.HTTP_404_NOT_FOUND,
#                 detail="data not found",
#             )
#         else:
#             return {"record": record_list, 
#                     "publishers": publishers,
#             "categories": categories,
#             "totalNumber": len(all_result_rows),'totalNumber2':len(all_result_rows),
#                     "feeMax": fee_max, "feeMin": fee_min
#                     }
#     except Exception as e:
#         logging.exception("An error occurred: %s", str(e))
#         raise

# # https://jo.igroupnet.com/jnlv2/detail/01499408
#   # 设置缓存时间为1小时
# @router.get("/detail/{issn}", tags=["JO"])
# async def get_issn_detail(issn: str,db_session: AsyncSession = Depends(get_async_db)):
#     # Fetch data from the database based on the ISSN
#     journal_meta = await db_session.execute(select(JOAllExcelDataModel).where(JOAllExcelDataModel.fix_issn == issn).distinct(JOAllExcelDataModel.title))
#     cited_counts = await db_session.execute(select(JOMetaCitationsCountModel).where(JOMetaCitationsCountModel.issn == issn))
#     international_collaboration_total = await db_session.execute(select(JOMetaInternationalTotalModel).where(JOMetaInternationalTotalModel.issn == issn))

#     journal_result = journal_meta.fetchone()
#     if journal_result:
#         journal_meta_result = journal_result[0]
#     cite_meta_result = cited_counts.fetchone()
#     if cite_meta_result:
#         cite_result = cite_meta_result[0]
#     collaboration_total_result = None  # Default value if no result is found
#     InternationalCollaboration = 0
#     result = international_collaboration_total.fetchone()
#     if result:
#         collaboration_total_result = result[0]
#         InternationalCollaboration = collaboration_total_result.international_collaboration_total/cite_result.count_issn

#     journal_s_fee = await db_session.execute(select(JOSpringerExcelDataModel).where(JOSpringerExcelDataModel.issn == issn))
#     journal_fee = None
#     if journal_s_fee:
#         fee_result = journal_s_fee.fetchone()
#         print(fee_result)
#         if fee_result:

#             journal_fee = {
#                 "EUR": fee_result[0].fee_eur,
#                 "GBP": fee_result[0].fee_gbp,
#                 "USD": fee_result[0].fee_usd,
#                 "License": fee_result[0].license,
#             }
#         else:
#             journal_fee = None
#     else:
#         journal_fee = None
#     open_access_result = await db_session.execute(
#             select(
#                 JOMetaOpenAccessModel.issn,
#                 JOMetaOpenAccessModel.colour,
#                 func.count().label("count")
#             )
#             .group_by(JOMetaOpenAccessModel.issn, JOMetaOpenAccessModel.colour)
#             .where(JOMetaOpenAccessModel.issn == issn)
#         )
#         # 將結果轉換為字典格式
#     journal_open_access_list = [
#             {"issn": row[0], "colour": row[1], "count": row[2]}
#             for row in open_access_result.fetchall()
#         ]
#     publication_years = await db_session.execute(select(JOMetaPublishedYearModel).where(JOMetaPublishedYearModel.issn == issn))
#     publication_year_counts = [{"year": str(year.year_published), "count": year.publication_count} for year in publication_years.scalars()]
#     sum_publication_year = sum(year["count"] for year in publication_year_counts)
#     journal_int_stats = await db_session.execute(select(JOMetaInternationalStatsModel).where(JOMetaInternationalStatsModel.issn == issn))
#     journal_int_stats_result = [{"country_code": str(affiliations_country.affiliations_country), "count": affiliations_country.country_count} for affiliations_country in journal_int_stats.scalars()]
#     # 20231219$
#     top_20_journal_int_stats = sorted(journal_int_stats_result, key=lambda x: x["count"], reverse=True)[:20]
#     has_more_journal_int_stats = len(journal_int_stats_result) > 20
#     # 
#     # 獲取指定 issn 的所有 topic 記錄
#     topics_result = await db_session.execute(
#         select(JOMetaTopicModel)
#         .where(JOMetaTopicModel.issn == issn)
#     )

#     topics = topics_result.scalars().all()

#     # 計算該 issn 的總 count
#     total_count = sum(topic.count_topic for topic in topics)
#     field_of_study_counts = Counter({topic.fields_of_study: topic.count_topic for topic in topics})
#     top_20_field_of_study = field_of_study_counts.most_common(20)
#     has_more_field_of_study = len(field_of_study_counts) > 20
#     field_of_study_list = [{"topic": topic[0], "count": topic[1], "percentage": round(topic[1] / total_count, 4)} for topic in top_20_field_of_study]
#     # 
#     is_open_access = (await db_session.scalar(
#         select(JOMetaIsOpenAccessModel.is_open_access)
#         .filter(JOMetaIsOpenAccessModel.issn == issn)
#     ) 
#     ) 
#     external_link = await db_session.execute(select(JOMetaExternalLinkModel).where(JOMetaExternalLinkModel.issn == issn))
#     external_result = external_link.fetchone()
#     if external_result:
#         external_link_result = external_result[0]
#         print('external_link_result = ',external_link_result)
#         if external_link_result:
#             extraInfo = {
#                 "issn": external_link_result.issn,
#                 "romeo_link": external_link_result.romeo_link,
#                 "homepage": external_link_result.homepage,
#                 "doaj_link": external_link_result.doaj_link,
#             }
#         else:
#             extraInfo = None
#     else:
#         extraInfo = None
#     int_year_stats = await db_session.execute(select(JOMetaInternationalYearStatsModel).where(JOMetaInternationalYearStatsModel.issn == issn))
#     int_year_stats_result = [{"year": str(year.year), "count": year.count} for year in int_year_stats.scalars()]

#     # stmt = select(JOMetaCountryModel).filter(JOMetaCountryModel.issn == issn)
#     # country_result = await db_session.execute(stmt)
#     # country_model_list = country_result.scalars().all()

#     # # 使用 Counter 來統計 affilications_country 出現的次數
#     # country_counter = Counter(country_model.affiliations_country for country_model in country_model_list if country_model.affiliations_country)

#     # top_20_countries = country_counter.most_common(20)
#     # has_more_countries = len(country_counter) > 20
#     # country_list = [{"country": country[0], "count": country[1]} for country in top_20_countries]
#     # 
#     raw_sql = text(f"SELECT affiliations_country FROM jo_meta_country_list WHERE issn = :issn")
#     result = await db_session.execute(raw_sql, {"issn": issn})
#     country_list = result.all()

#     if country_list:
#         country_counter = Counter(
#             country[0]  # assuming the result is a single column tuple
#             for country in country_list 
#             if country[0]
#         )
        
#         sorted_country_list = sorted(
#             [{"country_code": country, "count": count} for country, count in country_counter.items()],
#             key=lambda x: x['count'],
#             reverse=True
#         )
#         top_20_country_list = sorted_country_list[:20]
#         has_more_countries = len(sorted_country_list) > 20
#     # 
#     if journal_result:
#         stmt = select(JOMetaWarniongJournalModel).filter(func.lower(JOMetaWarniongJournalModel.journal_title) == journal_meta_result.title.lower())
#         warning_result = await db_session.execute(stmt)
#         warning_model_list = warning_result.scalars().all()
#         if warning_model_list:
#             warning_content = warning_model_list
#         else:
#             warning_content = None
#         response = {
#             "PublicationYear": publication_year_counts,
#             "sumPublicationYear": sum_publication_year,
#             "TimesCited": cite_result.total_scholarly_citations_count,
#             "CitationMean": cite_result.average_scholarly_citations_count,
#             "InternationalCollaboration": InternationalCollaboration,
#             "JournalMeta": 
#                 {
#                     "Title": journal_meta_result.title,
#                     "Issn": journal_meta_result.issn,
#                     "SJR_Best_Quartile": journal_meta_result.sjr_best_quartile,
#                     "Categories": journal_meta_result.categories,
#                     "Publisher": journal_meta_result.publisher,
#                     "sum_article": cite_result.count_issn,
#                     "sum_cited": cite_result.total_scholarly_citations_count,
#                     "warning": warning_content,
#                 }
#             ,
#             "JournalFee": journal_fee,
#             "JournalFee_DOAJ": journal_meta_result.doaj_fee,
#             "JournalOpenAccess": journal_open_access_list,
#             "JournalInternationalCollaborationYear": int_year_stats_result,
#             "sumOfStudyField": total_count,
#             "openaccess": is_open_access,  
#             "extraInfo": extraInfo,
#             "FieldOfStudy": field_of_study_list,
#             "HasMoreFieldOfStudy": has_more_field_of_study,
#             "JournalInternationalCollaboration": top_20_journal_int_stats,
#             "HasMoreJournalInternationalCollaboration": has_more_journal_int_stats,
#             "country_list": top_20_country_list,
#             "HasMoreCountries": has_more_countries,
#         }
#     else:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail="data not found",
#         )
#     return response
# @aiocache.cached(ttl=3600)  # 设置缓存时间为1小时
# @router.get("/field_of_study/{issn}", tags=["JO"])
# async def get_topics_count(issn: str, db_session: AsyncSession = Depends(get_async_db)):
#     # 根据传入的 ISSN 查询 JOMetaLensCountModel 数据，并按 count_topic 列的值从高到低进行排序
#     stmt = select(JOMetaTopicModel).filter(JOMetaTopicModel.issn == issn).order_by(desc(JOMetaTopicModel.count_topic))
#     result = await db_session.execute(stmt)
#     topics_model_list = result.scalars().all()

#     if topics_model_list:
#         total_count = sum(topic.count_topic for topic in topics_model_list)
#         field_of_study_list = [
#             {"topic": topic.fields_of_study, "count": topic.count_topic, "percentage": round(topic.count_topic / total_count, 4)}
#             for topic in topics_model_list
#         ]

#         response_data = {
#             "fields_of_study": field_of_study_list,
#         }
#         return response_data
#     else:
#         return {"message": f"JOMetaTopicModel not found for ISSN: {issn}"}
    
# @aiocache.cached(ttl=3600)  # 设置缓存时间为1小时
# @router.get("/journal_int_collaboration/{issn}", tags=["JO"])
# async def get_international(issn: str, db_session: AsyncSession = Depends(get_async_db)):
#     # 查询 JOMetaInternationalStatsModel 表中的数据
#     # stats_query = await db_session.execute(
#     #     select(JOMetaInternationalStatsModel).filter(JOMetaInternationalStatsModel.issn == issn)
#     # )
#     # stats = stats_query.scalars().all()
#     journal_int_stats = await db_session.execute(select(JOMetaInternationalStatsModel).where(JOMetaInternationalStatsModel.issn == issn))
#     journal_int_stats_result = [{"country_code": str(affiliations_country.affiliations_country), "count": affiliations_country.country_count} for affiliations_country in journal_int_stats.scalars()]
#     sort_journal_int_stats = sorted(journal_int_stats_result, key=lambda x: x["count"], reverse=True)
#     # 构造返回结果
#     response_data = {
#             "JournalInternationalCollaboration": sort_journal_int_stats,
#         }
#     return response_data




# # @aiocache.cached(ttl=3600)  # 设置缓存时间为1小时
# # @router.get("/country_list2/{issn}", tags=["JO"])
# # async def get_open_access(issn: str, db_session: AsyncSession = Depends(get_async_db)):
# #     stmt = select(JOMetaCountryModel).where(JOMetaCountryModel.issn == issn)

# #     result = await db_session.execute(stmt)
# #     country_model_list = result.scalars().all()

# #     # 使用 Counter 來統計 affiliations_country 出現的次數
# #     if country_model_list:
# #         country_counter = Counter(country_model.affiliations_country for country_model in country_model_list if country_model.affiliations_country)
        
# #         # 將 Counter 轉換為列表，每個元素是一個字典，表示一個國家及其出現次數
# #         country_list = [{"country": country, "count": count} for country, count in country_counter.items()]

# #         # 根據 count 數量由大到小排序
# #         sorted_country_list = sorted(country_list, key=lambda x: x['count'], reverse=True)

# #         response_data = {
# #             "country_list": sorted_country_list,
# #         }
# #         return response_data
# #     else:
# #         return {"message": f"JOMetaCountryModel not found for ISSN: {issn}"}

# @aiocache.cached(ttl=3600)
# @router.get("/country_list/{issn}", tags=["JO"])
# async def get_open_access(issn: str, db_session: AsyncSession = Depends(get_async_db)):
#     # 使用 text 函數構建原始 SQL 查詢字符串
#     raw_sql = text(f"SELECT affiliations_country FROM jo_meta_country_list WHERE issn = :issn")
#     result = await db_session.execute(raw_sql, {"issn": issn})
#     country_list = result.all()

#     if country_list:
#         country_counter = Counter(
#             country[0]  # assuming the result is a single column tuple
#             for country in country_list 
#             if country[0]
#         )
        
#         sorted_country_list = sorted(
#             [{"country": country, "count": count} for country, count in country_counter.items()],
#             key=lambda x: x['count'],
#             reverse=True
#         )

#         response_data = {
#             "country_list": sorted_country_list,
#         }
#         return response_data
#     else:
#         return {"message": f"JOMetaCountryModel not found for ISSN: {issn}"}