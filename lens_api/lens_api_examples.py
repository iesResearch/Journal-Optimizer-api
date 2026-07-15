import os
import json
import asyncio
from typing import Dict, List, Any, Optional, Union
from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import aiohttp
from pydantic import BaseModel
import logging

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

app = FastAPI(
    title="Lens API Explorer",
    description="預覽Lens API搜索結果和聚合結果的工具",
    version="1.0.0"
)

# 啟用CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允許所有來源
    allow_credentials=True,
    allow_methods=["*"],  # 允許所有方法
    allow_headers=["*"],  # 允許所有標頭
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
    headers = {
        "Authorization": f"Bearer {SCHOLAR_API_KEY}",
        "Content-Type": "application/json"
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            logger.info(f"Sending request to Lens Scholar API: {json.dumps(query_payload)[:200]}...")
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
                logger.info(f"Got response from Lens Scholar API with {result.get('results', 0)} results")
                return result
    except aiohttp.ClientError as e:
        logger.error(f"API connection error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"API connection error: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error during API request: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")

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
            logger.info(f"Sending request to Lens Aggregation API: {json.dumps(query_payload)[:200]}...")
            async with session.post(
                LENS_AGGREGATION_API_URL,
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
                logger.info(f"Got response from Lens Aggregation API")
                return result
    except aiohttp.ClientError as e:
        logger.error(f"API connection error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"API connection error: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error during API request: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")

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
@app.get("/", response_class=HTMLResponse)
async def root():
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
                        """ + "".join([f'<a href="/api/scholar/example/{key}">{example["name"]}</a> - {example["description"]}<br>' for key, example in EXAMPLE_SCHOLAR_QUERIES.items()]) + """
                    </div>
                    <p>自定義查詢: <a href="/docs#/default/search_scholar_api_api_scholar_search_post">使用Swagger UI</a></p>
                </div>
                
                <div class="card">
                    <h2>Aggregation API 示例</h2>
                    <p>Aggregation API 返回聚合統計數據和分析結果，適合生成概覽、趨勢分析和統計報告。</p>
                    <div class="example">
                        <h3>示例查詢:</h3>
                        """ + "".join([f'<a href="/api/aggregation/example/{key}">{example["name"]}</a> - {example["description"]}<br>' for key, example in EXAMPLE_AGGREGATION_QUERIES.items()]) + """
                    </div>
                    <p>自定義查詢: <a href="/docs#/default/search_aggregation_api_api_aggregation_search_post">使用Swagger UI</a></p>
                </div>
                
                <div class="card">
                    <h2>API文檔</h2>
                    <p>查看完整的API文檔和測試接口:</p>
                    <ul>
                        <li><a href="/docs">Swagger UI</a></li>
                        <li><a href="/redoc">ReDoc</a></li>
                    </ul>
                </div>
            </div>
        </body>
    </html>
    """

@app.get("/api/scholar/example/{example_id}")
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

@app.get("/api/aggregation/example/{example_id}")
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

@app.post("/api/scholar/search")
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

@app.post("/api/aggregation/search")
async def search_aggregation_api(request: AggregationRequest):
    """
    執行自定義Aggregation API查詢
    """
    result = await query_aggregation_api(request.dict())
    return result

# 示例查詢列表API
@app.get("/api/examples/scholar")
async def list_scholar_examples():
    """
    列出所有Scholar API示例查詢
    """
    return EXAMPLE_SCHOLAR_QUERIES

@app.get("/api/examples/aggregation")
async def list_aggregation_examples():
    """
    列出所有Aggregation API示例查詢
    """
    return EXAMPLE_AGGREGATION_QUERIES

# 自定義查詢參數API
@app.get("/api/scholar/custom")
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

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000) 