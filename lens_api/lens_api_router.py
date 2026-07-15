import os
import json
from typing import Dict, List, Any, Optional
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import HTMLResponse
from dotenv import load_dotenv
import aiohttp
from pydantic import BaseModel
import logging
from datetime import datetime

# 加載環境變量
load_dotenv()

# 設置日誌
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Lens API URLs
LENS_SCHOLAR_API_URL = "https://api.lens.org/scholarly/search"
LENS_AGGREGATION_API_URL = "https://api.lens.org/scholarly/aggregate"

# 從環境變量獲取API KEY
SCHOLAR_API_KEY = os.getenv("Scholar_API")
AGGREGATION_API_KEY = os.getenv("Aggregation_API")

router = APIRouter(
    prefix="/lens",
    tags=["Lens API"],
    responses={404: {"description": "Not found"}},
)

# Pydantic模型用於API請求
class ScholarlySearchRequest(BaseModel):
    query: Dict[str, Any]
    size: int = 10
    include: Optional[List[str]] = None
    exclude: Optional[List[str]] = None
    sort: Optional[List[Dict[str, str]]] = None
    from_offset: Optional[int] = None
    scroll: Optional[str] = None
    scroll_id: Optional[str] = None


class AggregationRequest(BaseModel):
    query: Dict[str, Any]
    aggregations: Dict[str, Any]
    size: int = 0


# 查詢Lens Scholar API的函數
async def query_scholar_api(query_payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    查詢Lens Scholar API並返回結果
    """
    # 檢查API密鑰是否存在
    if not SCHOLAR_API_KEY:
        logger.error("Scholar API KEY is missing in environment variables")
        raise HTTPException(status_code=401, detail="API key not configured")
    
    # 輸出API密鑰的前5個字符，用於調試
    masked_key = SCHOLAR_API_KEY[:5] + "*" * 10 if SCHOLAR_API_KEY else "None"
    logger.info(f"Using Scholar API key starting with: {masked_key}")
    
    headers = {
        "Authorization": f"Bearer {SCHOLAR_API_KEY}",
        "Content-Type": "application/json"
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            logger.info(f"Sending request to Lens Scholar API with headers: {headers}")
            logger.info(f"Request payload: {json.dumps(query_payload)[:200]}...")
            async with session.post(
                LENS_SCHOLAR_API_URL,
                headers=headers,
                json=query_payload
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"API request failed with status {response.status}: {error_text}")
                    raise HTTPException(
                        status_code=response.status,
                        detail=f"API request failed: {error_text}"
                    )
                
                result = await response.json()
                logger.info("Got response from Lens Scholar API")
                return result
    except aiohttp.ClientError as e:
        logger.error(f"API connection error: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail=f"API connection error: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail=f"Unexpected error: {str(e)}"
        )


# 查詢Lens Aggregation API的函數
async def query_aggregation_api(query_payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    查詢Lens Aggregation API並返回結果
    """
    headers = {
        "Authorization": f"Bearer {AGGREGATION_API_KEY}",
        "Content-Type": "application/json"
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            logger.info("Sending request to Lens Aggregation API")
            async with session.post(
                LENS_AGGREGATION_API_URL,
                headers=headers,
                json=query_payload
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"API request failed: {error_text}")
                    raise HTTPException(
                        status_code=response.status,
                        detail=f"API request failed: {error_text}"
                    )
                
                result = await response.json()
                logger.info("Got response from Lens Aggregation API")
                return result
    except aiohttp.ClientError as e:
        logger.error(f"API connection error: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail=f"API connection error: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail=f"Unexpected error: {str(e)}"
        )


# 示例查詢
EXAMPLE_SCHOLAR_QUERIES = {
    "basic_title_search": {
        "name": "基本標題搜索",
        "description": "搜索標題中包含 'machine learning' 的論文",
        "query": {
            "query": {
                "match_phrase": {
                    "title": "machine learning"
                }
            },
            "size": 5,
            "include": ["title", "authors.display_name", "year_published", "source.title"]
        }
    },
    "publication_filter": {
        "name": "按發表年份篩選",
        "description": "搜索2020年後發表的人工智能相關論文",
        "query": {
            "query": {
                "bool": {
                    "must": [
                        {"match_phrase": {"title": "artificial intelligence"}},
                        {"range": {"year_published": {"gte": 2020}}}
                    ]
                }
            },
            "size": 5,
            "sort": [{"year_published": "desc"}],
            "include": ["title", "authors.display_name", "year_published", "source.title"]
        }
    },
    "author_search": {
        "name": "作者搜索",
        "description": "搜索特定作者的論文",
        "query": {
            "query": {
                "match": {
                    "authors.display_name": "Andrew Ng"
                }
            },
            "size": 5,
            "include": ["title", "authors.display_name", "year_published", "source.title"]
        }
    }
}

EXAMPLE_AGGREGATION_QUERIES = {
    "publication_trend": {
        "name": "研究領域趨勢分析",
        "description": "分析 'machine learning' 相關論文在各年份的發表趨勢",
        "query": {
            "query": {
                "match_phrase": {
                    "title": "machine learning"
                }
            },
            "aggregations": {
                "by_year": {
                    "terms": {
                        "field": "year_published",
                        "size": 20,
                        "order": {"_key": "desc"}
                    }
                }
            },
            "size": 0
        }
    },
    "source_analysis": {
        "name": "期刊來源分析",
        "description": "分析 'deep learning' 論文發表最多的期刊",
        "query": {
            "query": {
                "match_phrase": {
                    "title": "deep learning"
                }
            },
            "aggregations": {
                "by_source": {
                    "terms": {
                        "field": "source.title.keyword",
                        "size": 10
                    }
                }
            },
            "size": 0
        }
    },
    "field_distribution": {
        "name": "研究領域分佈",
        "description": "分析 'artificial intelligence' 論文的研究領域分佈",
        "query": {
            "query": {
                "match_phrase": {
                    "title": "artificial intelligence"
                }
            },
            "aggregations": {
                "by_field": {
                    "terms": {
                        "field": "fields_of_study.keyword",
                        "size": 15
                    }
                }
            },
            "size": 0
        }
    }
}


# API路由
@router.get("/", response_class=HTMLResponse)
async def lens_api_home():
    """返回API文檔的HTML頁面"""
    return """
    <html>
        <head>
            <title>Lens API Explorer</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                h1 { color: #333; }
                a { color: #0066cc; text-decoration: none; }
                a:hover { text-decoration: underline; }
                .container { max-width: 800px; margin: 0 auto; }
                .card { border: 1px solid #ddd; padding: 20px; margin: 20px 0; border-radius: 5px; }
                .card h2 { margin-top: 0; }
                .example { background-color: #f8f9fa; padding: 10px; margin: 10px 0; border-radius: 3px; }
                .example a { display: block; margin: 5px 0; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>Lens API Explorer</h1>
                <p>這個工具可以幫助你探索Lens API的功能，查看Scholar API和Aggregation API的示例查詢和結果。</p>
                
                <div class="card">
                    <h2>Scholar API 示例</h2>
                    <p>Scholar API 返回個別學術記錄的詳細信息，適合檢索和分析單個文件、專利或學者的詳細信息。</p>
                    <div class="example">
                        <h3>示例查詢:</h3>
                        """ + "".join([f'<a href="/lens/scholar/example/{key}">{example["name"]}</a> - {example["description"]}<br>' for key, example in EXAMPLE_SCHOLAR_QUERIES.items()]) + """
                    </div>
                    <p>自定義查詢: <a href="/docs#/Lens%20API/search_scholar_api_lens_scholar_search_post">使用Swagger UI</a></p>
                </div>
                
                <div class="card">
                    <h2>Aggregation API 示例</h2>
                    <p>Aggregation API 返回聚合統計數據和分析結果，適合生成概覽、趨勢分析和統計報告。</p>
                    <div class="example">
                        <h3>示例查詢:</h3>
                        """ + "".join([f'<a href="/lens/aggregation/example/{key}">{example["name"]}</a> - {example["description"]}<br>' for key, example in EXAMPLE_AGGREGATION_QUERIES.items()]) + """
                    </div>
                    <p>自定義查詢: <a href="/docs#/Lens%20API/search_aggregation_api_lens_aggregation_search_post">使用Swagger UI</a></p>
                </div>
            </div>
        </body>
    </html>
    """


@router.get("/scholar/example/{example_id}")
async def get_scholar_example(example_id: str):
    """
    取得Scholar API範例查詢結果
    """
    if example_id not in EXAMPLE_SCHOLAR_QUERIES:
        raise HTTPException(status_code=404, detail=f"Example '{example_id}' not found")
    
    example = EXAMPLE_SCHOLAR_QUERIES[example_id]
    result = await query_scholar_api(example["query"])
    
    return {
        "example": {
            "name": example["name"],
            "description": example["description"],
            "query": example["query"]
        },
        "result": result
    }


@router.get("/aggregation/example/{example_id}")
async def get_aggregation_example(example_id: str):
    """
    取得Aggregation API範例查詢結果
    """
    if example_id not in EXAMPLE_AGGREGATION_QUERIES:
        raise HTTPException(status_code=404, detail=f"Example '{example_id}' not found")
    
    example = EXAMPLE_AGGREGATION_QUERIES[example_id]
    result = await query_aggregation_api(example["query"])
    
    return {
        "example": {
            "name": example["name"],
            "description": example["description"],
            "query": example["query"]
        },
        "result": result
    }


@router.post("/scholar/search")
async def search_scholar_api(request: ScholarlySearchRequest):
    """
    執行自定義Scholar API查詢
    """
    # 轉換請求格式
    query_payload = {
        "query": request.query,
        "size": request.size
    }
    
    if request.include:
        query_payload["include"] = request.include
    
    if request.exclude:
        query_payload["exclude"] = request.exclude
    
    if request.sort:
        query_payload["sort"] = request.sort
    
    if request.from_offset is not None:
        query_payload["from"] = request.from_offset
    
    if request.scroll:
        query_payload["scroll"] = request.scroll
    
    if request.scroll_id:
        query_payload["scroll_id"] = request.scroll_id
    
    result = await query_scholar_api(query_payload)
    return result


# 加入帶有token參數的API端點，方便從Swagger UI測試
@router.post("/scholar/search_with_token")
async def search_scholar_with_token(
    request: ScholarlySearchRequest,
    token: str = Query(None, description="Lens API Token，不提供則使用環境變量配置的token")
):
    """
    執行自定義Scholar API查詢，允許覆蓋API Token
    """
    # 轉換請求格式
    query_payload = {
        "query": request.query,
        "size": request.size
    }
    
    if request.include:
        query_payload["include"] = request.include
    
    if request.exclude:
        query_payload["exclude"] = request.exclude
    
    if request.sort:
        query_payload["sort"] = request.sort
    
    if request.from_offset is not None:
        query_payload["from"] = request.from_offset
    
    if request.scroll:
        query_payload["scroll"] = request.scroll
    
    if request.scroll_id:
        query_payload["scroll_id"] = request.scroll_id
    
    # 使用提供的token或默認token
    headers = {
        "Authorization": f"Bearer {token or SCHOLAR_API_KEY}",
        "Content-Type": "application/json"
    }
    
    # 如果使用自定義token，輸出其前5個字符
    if token:
        masked_token = token[:5] + "*" * 10
        logger.info(f"Using custom token starting with: {masked_token}")
    
    try:
        async with aiohttp.ClientSession() as session:
            logger.info(f"Sending request with custom token")
            logger.info(f"Request payload: {json.dumps(query_payload)[:200]}...")
            async with session.post(
                LENS_SCHOLAR_API_URL,
                headers=headers,
                json=query_payload
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"API request failed with status {response.status}: {error_text}")
                    raise HTTPException(
                        status_code=response.status,
                        detail=f"API request failed: {error_text}"
                    )
                
                result = await response.json()
                logger.info("Got response from Lens Scholar API")
                return result
    except aiohttp.ClientError as e:
        logger.error(f"API connection error: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail=f"API connection error: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail=f"Unexpected error: {str(e)}"
        )


@router.post("/aggregation/search")
async def search_aggregation_api(request: AggregationRequest):
    """
    執行自定義Aggregation API查詢
    """
    result = await query_aggregation_api(request.dict())
    return result


# 示例查詢列表API
@router.get("/examples/scholar")
async def list_scholar_examples():
    """
    列出所有Scholar API示例查詢
    """
    return EXAMPLE_SCHOLAR_QUERIES


@router.get("/examples/aggregation")
async def list_aggregation_examples():
    """
    列出所有Aggregation API示例查詢
    """
    return EXAMPLE_AGGREGATION_QUERIES


# 自定義查詢參數API
@router.get("/scholar/custom")
async def custom_scholar_search(
    query_string: str = Query(..., description="查詢字符串"),
    field: str = Query("title", description="查詢欄位"),
    query_type: str = Query("match_phrase", description="查詢類型"),
    size: int = Query(5, description="結果數量")
):
    """
    使用URL參數進行簡單的Scholar查詢
    """
    query_payload = {
        "query": {
            query_type: {
                field: query_string
            }
        },
        "size": size,
        "include": ["title", "authors.display_name", "year_published", "source.title"]
    }
    
    result = await query_scholar_api(query_payload)
    return result


# 添加便捷的最近3年學術文獻查詢端點
@router.get("/scholar/recent-years")
async def get_recent_years_scholarly(
    years: int = Query(3, description="最近幾年的文獻"), 
    size: int = Query(20, description="返回結果數量"),
    field: str = Query(None, description="特定領域或關鍵詞"),
    sort_by: str = Query("year_published:desc", description="排序方式")
):
    """
    查詢最近幾年的學術文獻
    
    此API會返回指定年數內發表的學術文獻，預設為最近3年。
    可以透過field參數指定關鍵詞，例如"machine learning"。
    """
    current_year = datetime.now().year
    start_year = current_year - years
    
    # 解析排序方式
    sort_parts = sort_by.split(":")
    sort_field = sort_parts[0]
    sort_order = sort_parts[1] if len(sort_parts) > 1 else "desc"
    
    # 構建基本查詢
    query_must = [
        {
            "range": {
                "year_published": {
                    "gte": start_year
                }
            }
        }
    ]
    
    # 如果提供了特定領域，添加到查詢
    if field:
        query_must.append({
            "match_phrase": {
                "title": field
            }
        })
    
    # 構建完整查詢
    query_payload = {
        "query": {
            "bool": {
                "must": query_must
            }
        },
        "size": size,
        "sort": [
            {sort_field: sort_order}
        ],
        "include": [
            "title", 
            "authors.display_name", 
            "year_published", 
            "source.title",
            "external_ids",
            "open_access",
            "fields_of_study"
        ]
    }
    
    result = await query_scholar_api(query_payload)
    
    # 添加額外的說明信息
    return {
        "info": f"查詢從{start_year}年至今的學術文獻",
        "query_params": {
            "years": years,
            "size": size,
            "field": field,
            "sort_by": sort_by
        },
        "query": query_payload,
        "results": result
    }


# 添加用於分析最近幾年學術趨勢的端點
@router.get("/scholar/trends")
async def get_scholarly_trends(
    years: int = Query(3, description="最近幾年的趨勢"), 
    field: str = Query(None, description="研究領域，例如'machine learning'")
):
    """
    分析最近幾年學術文獻的趨勢
    
    返回指定研究領域在最近幾年的發表趨勢、主要期刊和研究領域分佈。
    """
    current_year = datetime.now().year
    start_year = current_year - years
    
    # 構建基本查詢條件
    query_must = [
        {
            "range": {
                "year_published": {
                    "gte": start_year
                }
            }
        }
    ]
    
    # 如果提供了特定領域，添加到查詢
    if field:
        query_must.append({
            "match_phrase": {
                "title": field
            }
        })
    
    # 構建完整查詢
    query_payload = {
        "query": {
            "bool": {
                "must": query_must
            }
        },
        "aggregations": {
            "by_year": {
                "terms": {
                    "field": "year_published",
                    "size": years + 1,
                    "order": {"_key": "desc"}
                }
            },
            "by_source": {
                "terms": {
                    "field": "source.title.keyword",
                    "size": 10
                }
            },
            "by_field": {
                "terms": {
                    "field": "fields_of_study.keyword",
                    "size": 15
                }
            }
        },
        "size": 0
    }
    
    result = await query_aggregation_api(query_payload)
    
    # 添加額外的說明信息
    return {
        "info": f"分析從{start_year}年至今的學術趨勢",
        "query_params": {
            "years": years,
            "field": field
        },
        "query": query_payload,
        "results": result
    } 