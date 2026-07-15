from openai import OpenAI
import os
import json
import logging
from db import get_async_db
from sqlalchemy.ext.asyncio import AsyncSession
import asyncio
from sqlalchemy import func, select, or_, String, cast
from sqlalchemy.dialects.postgresql import ARRAY
from models.jo_all_excel import JOAllExcelDataModel
from collections import Counter
import httpx

# 創建自定義 HTTP 客戶端,移除 proxies 支持
http_client = httpx.Client(
    timeout=60.0,
    limits=httpx.Limits(
        max_keepalive_connections=5,
        max_connections=10
    )
)

# 初始化 OpenAI 客戶端
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise RuntimeError("OPENAI_API_KEY is required")

client = OpenAI(
    api_key=OPENAI_API_KEY,
    http_client=http_client
)

# 初始化 data_summary 为空字典
data_summary = {
    "categories": [],
    "publishers": [],
    "journals": []
}

async def update_data_summary():
    global data_summary
    try:
        async for session in get_async_db():
            try:
                # 获取最常见的类别
                categories_result = await session.execute(
                    select(func.unnest(cast(JOAllExcelDataModel.categories, ARRAY(String))).label('category'),
                           func.count().label('count'))
                    .group_by('category')
                    .order_by(func.count().desc())
                    .limit(20)
                )
                categories = categories_result.fetchall()
                
                # 获取出版商列表
                publishers_result = await session.execute(
                    select(JOAllExcelDataModel.publisher, func.count().label('count'))
                    .group_by(JOAllExcelDataModel.publisher)
                    .order_by(func.count().desc())
                    .limit(20)
                )
                publishers = publishers_result.fetchall()
                
                # 获取期刊名称列表
                journals_result = await session.execute(
                    select(JOAllExcelDataModel.title)
                    .order_by(func.random())
                    .limit(100)
                )
                journals = journals_result.fetchall()

                # 获取常见的研究领域或关键词（如果存在）
                if hasattr(JOAllExcelDataModel, 'keywords'):
                    keywords_result = await session.execute(
                        select(func.unnest(cast(JOAllExcelDataModel.keywords, ARRAY(String))).label('keyword'),
                               func.count().label('count'))
                        .group_by('keyword')
                        .order_by(func.count().desc())
                        .limit(50)
                    )
                    keywords = keywords_result.fetchall()
                else:
                    keywords = []

                data_summary = {
                    "categories": [c.category for c in categories],
                    "publishers": [p.publisher for p in publishers],
                    "journals": [j.title for j in journals],
                    "keywords": [k.keyword for k in keywords] if keywords else []
                }
                logging.info("Data summary updated successfully")
            except Exception as e:
                logging.error(f"Failed to update data summary: {str(e)}")
            finally:
                await session.close()
    except Exception as e:
        logging.error(f"Failed to create database session: {str(e)}")

async def update_summary_periodically():
    while True:
        await update_data_summary()
        await asyncio.sleep(86400)  # 每24小时更新一次

async def validate_suggestions(suggestions):
    valid_suggestions = []
    try:
        async for session in get_async_db():
            try:
                for suggestion in suggestions:
                    count = await session.execute(
                        select(func.count())
                        .where(or_(
                            JOAllExcelDataModel.title.ilike(f"%{suggestion}%"),
                            cast(JOAllExcelDataModel.categories, String).ilike(f"%{suggestion}%")
                        ))
                    )
                    result_count = count.scalar()
                    logging.info(f"Suggestion '{suggestion}' matched {result_count} records")
                    if result_count > 0:
                        valid_suggestions.append(suggestion)
                    else:
                        logging.warning(f"Suggestion '{suggestion}' did not match any records")
            except Exception as e:
                logging.error(f"Error while validating suggestion '{suggestion}': {str(e)}")
            finally:
                await session.close()
    except Exception as e:
        logging.error(f"Failed to validate suggestions: {str(e)}")
    
    logging.info(f"Valid suggestions: {valid_suggestions}")
    return valid_suggestions

async def convert_natural_language_to_query(query: str):
    global data_summary
    
    if not any(data_summary.values()):
        await update_data_summary()
    
    prompt = f"""
    Given the following natural language query about academic journals:
    "{query}"

    And considering the following data from our journal database:
    Categories: {', '.join(data_summary.get('categories', ['No categories available']))}
    Publishers: {', '.join(data_summary.get('publishers', ['No publishers available']))}
    Sample Journals: {', '.join(data_summary.get('journals', ['No journals available'])[:10])}
    Common Keywords: {', '.join(data_summary.get('keywords', ['No keywords available'])[:20])}

    Convert this query into a JSON object with the following structure:
    {{
        "api_params": {{
            "param": "main search term",
            "filter_in": {{
                // any relevant filters based on the query and our data
            }},
            "list_post_request": {{
                "num": 50,
                "page": 1,
                "sort": "desc",
                "op": "title"
            }}
        }}
    }}

    Ensure that:
    1. The "param" is the most relevant keyword or phrase from the query, considering our database content.
    2. If applicable, add relevant filters to the "filter_in" object based on the query and our data.
    3. The output is a valid JSON object.
    4. Do not include any explanatory text outside the JSON object.
    """

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a helpful assistant that converts natural language queries into structured API requests based on the actual content of our academic journal database."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=1000,
            temperature=0.7
        )

        generated_content = response.choices[0].message.content.strip()
        logging.info(f"Generated content: {generated_content}")

        result = json.loads(generated_content)
        if not result['api_params']['param']:
            result['api_params']['param'] = query.split()[0]
        
        return result
    except Exception as e:
        logging.error(f"An error occurred in convert_natural_language_to_query: {str(e)}")
        return {
            "api_params": {
                "param": query.split()[0],
                "filter_in": {},
                "list_post_request": {
                    "num": 50,
                    "page": 1,
                    "sort": "desc",
                    "op": "title"
                }
            }
        }

async def generate_ai_suggestions(query: str, search_results: dict, db_session: AsyncSession):
    total_records = search_results.get('totalNumber', 0)
    records = search_results.get('record', [])
    categories = search_results.get('categories', [])
    publishers = search_results.get('publishers', [])

    # 提取字段研究主题
    field_of_study = [topic for record in records for topic in record.get('FieldOfStudy', [])]
    top_field_of_study = Counter([topic['topic'] for topic in field_of_study]).most_common(5)

    # 提取语言
    languages = list(set([lang for record in records for lang in record.get('languages', [])]))

    prompt = f"""
    Given the original query: "{query}"

    And the following search results summary:
    Total records found: {total_records}
    Categories: {json.dumps(categories)}
    Publishers: {json.dumps(publishers)}
    Top Field of Study: {json.dumps(top_field_of_study)}
    Languages: {json.dumps(languages)}

    Generate 5 suggestions for refining or expanding the search. These suggestions should:
    1. Be based on the original query and the actual search results provided.
    2. Include specific categories, publishers, field of study topics, or languages found in the results.
    3. Be formatted as complete search queries that can be directly used and are likely to return results.
    4. Be diverse, covering different aspects of the search results.
    5. Use the following format for each suggestion: "original query AND additional filter"

    Provide the suggestions in a JSON array format.
    """

    try:
        response = client.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "You are a helpful assistant that provides search suggestions based on actual search results. Only suggest filters that are present in the provided data."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=1000,
            temperature=0.7
        )

        suggestions = json.loads(response.choices[0].message.content.strip())
        return suggestions

    except Exception as e:
        logging.error(f"An error occurred in generate_ai_suggestions: {str(e)}")
        return []

# 在应用启动时运行这个函数
async def initialize_data_summary():
    await update_data_summary()
    asyncio.create_task(update_summary_periodically())

if __name__ == '__main__':
    asyncio.run(initialize_data_summary())
    query = "Find open access journals about computer science published by Elsevier"
    result = asyncio.run(convert_natural_language_to_query(query))
    print(json.dumps(result, indent=2))