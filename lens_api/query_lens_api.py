import sys
import os
import asyncio
import json
import logging
import aiohttp
from datetime import datetime
from argparse import ArgumentParser
from typing import Dict, List, Optional, Any, Union

# Add the parent directory to the Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 設置日誌
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Lens API URL
LENS_API_BASE_URL = "https://api.lens.org/scholarly/search"
# 替換成你的 API KEY
LENS_API_KEY = "YOUR_LENS_API_KEY"

# 定義顏色代碼（與 index_abstracts.py 保持一致）
BLUE = '\033[94m'
GREEN = '\033[92m'
YELLOW = '\033[93m'
RED = '\033[91m'
ENDC = '\033[0m'
BOLD = '\033[1m'

# 默認查詢參數
DEFAULT_QUERY = {
    "query": {
        "match_phrase": {
            "title": "machine learning"
        }
    },
    "size": 10
}

async def query_lens_api(
    query_payload: Dict[str, Any],
    api_key: str = LENS_API_KEY
) -> Dict[str, Any]:
    """
    查詢 Lens API 並返回結果
    
    Args:
        query_payload: 要發送的查詢，符合 Lens API 格式
        api_key: Lens API 的 API KEY
    
    Returns:
        API 回應的 JSON 數據
    """
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            logger.info(f"Sending request to Lens API: {query_payload}")
            async with session.post(
                LENS_API_BASE_URL,
                headers=headers,
                json=query_payload
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"API request failed with status {response.status}: {error_text}")
                    return {"error": f"API request failed: {error_text}"}
                
                result = await response.json()
                logger.info(f"Got response from Lens API with {len(result.get('results', []))} results")
                return result
    except aiohttp.ClientError as e:
        logger.error(f"API connection error: {str(e)}")
        return {"error": f"API connection error: {str(e)}"}
    except Exception as e:
        logger.error(f"Unexpected error during API request: {str(e)}")
        return {"error": f"Unexpected error: {str(e)}"}

def create_lens_query(
    query_type: str = "match_phrase",
    field: str = "title",
    value: str = "machine learning",
    sort_by: Optional[List[Dict[str, str]]] = None,
    size: int = 10,
    include_fields: Optional[List[str]] = None,
    exclude_fields: Optional[List[str]] = None,
    min_score: Optional[float] = None,
    from_offset: Optional[int] = None,
    scroll: Optional[str] = None,
    scroll_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    創建 Lens API 查詢
    
    Args:
        query_type: 查詢類型，如 "match_phrase", "term", "terms", "match", "range", "bool" 等
        field: 要查詢的欄位
        value: 查詢的值
        sort_by: 排序方式，例如 [{"year_published": "desc"}, {"relevance": "desc"}]
        size: 每頁結果數量
        include_fields: 要包含的欄位列表
        exclude_fields: 要排除的欄位列表
        min_score: 最小分數閾值
        from_offset: 起始偏移
        scroll: 滾動上下文的生存時間（如 "1m"）
        scroll_id: 滾動 ID
    
    Returns:
        符合 Lens API 格式的查詢字典
    """
    # 處理滾動查詢
    if scroll_id:
        return {
            "scroll_id": scroll_id,
            "scroll": scroll or "1m"
        }
    
    # 構建基本查詢
    query_payload = {}
    
    # 處理不同查詢類型
    if query_type == "query_string":
        query_payload["query"] = value
    else:
        if query_type == "bool":
            # 特殊處理 bool 查詢
            query_payload["query"] = {"bool": value}
        else:
            # 其他查詢類型
            query_payload["query"] = {query_type: {field: value}}
    
    # 添加大小
    query_payload["size"] = size
    
    # 添加起始偏移（如果提供）
    if from_offset is not None:
        query_payload["from"] = from_offset
    
    # 添加排序（如果提供）
    if sort_by:
        query_payload["sort"] = sort_by
    
    # 添加投影（如果提供）
    if include_fields:
        query_payload["include"] = include_fields
    
    if exclude_fields:
        query_payload["exclude"] = exclude_fields
    
    # 添加滾動參數（如果提供）
    if scroll:
        query_payload["scroll"] = scroll
    
    # 添加最小分數（如果提供）
    if min_score is not None:
        query_payload["min_score"] = min_score
    
    return query_payload

def print_result(result: Dict[str, Any], output_format: str = "human"):
    """
    以可讀格式輸出結果
    
    Args:
        result: API 回應的結果
        output_format: 輸出格式 ("human" 或 "json")
    """
    if output_format == "json":
        print(json.dumps(result, indent=2))
        return
    
    # 檢查錯誤
    if "error" in result:
        print(f"{RED}{BOLD}Error:{ENDC} {result['error']}")
        return
    
    # 檢查是否有結果
    if "results" not in result or not result["results"]:
        print(f"{YELLOW}{BOLD}No results found{ENDC}")
        return
    
    # 輸出基本信息
    print(f"{BLUE}{BOLD}{'='*50}{ENDC}")
    print(f"{GREEN}{BOLD}Results: {len(result['results'])}{ENDC}")
    if "total" in result:
        print(f"{GREEN}{BOLD}Total matches: {result['total']}{ENDC}")
    if "max_score" in result:
        print(f"{GREEN}{BOLD}Max score: {result['max_score']}{ENDC}")
    print(f"{BLUE}{BOLD}{'='*50}{ENDC}\n")
    
    # 輸出每個結果
    for i, item in enumerate(result["results"]):
        print(f"{BOLD}Result {i+1}:{ENDC}")
        
        # 標題
        if "title" in item:
            print(f"{BOLD}Title:{ENDC} {item['title']}")
        
        # 作者
        if "authors" in item and item["authors"]:
            authors = ", ".join([author.get("display_name", "Unknown") for author in item["authors"]])
            print(f"{BOLD}Authors:{ENDC} {authors}")
        
        # 出版年份
        if "year_published" in item:
            print(f"{BOLD}Year:{ENDC} {item['year_published']}")
        
        # 來源
        if "source" in item and "title" in item["source"]:
            print(f"{BOLD}Source:{ENDC} {item['source']['title']}")
        
        # 外部 ID
        if "external_ids" in item:
            for id_type, id_value in item["external_ids"].items():
                print(f"{BOLD}{id_type}:{ENDC} {id_value}")
        
        # 摘要（截斷摘要以保持可讀性）
        if "abstract" in item and item["abstract"]:
            abstract = item["abstract"]
            if len(abstract) > 300:
                abstract = abstract[:300] + "..."
            print(f"{BOLD}Abstract:{ENDC} {abstract}")
        
        print(f"{BLUE}{'='*50}{ENDC}\n")
    
    # 如果有滾動 ID，則顯示
    if "scroll_id" in result:
        print(f"{YELLOW}{BOLD}Scroll ID for next page:{ENDC} {result['scroll_id']}")

async def run_example_queries():
    """執行一些示例查詢"""
    print(f"{BOLD}{YELLOW}Running example queries...{ENDC}")
    
    # 示例 1: 簡單標題查詢
    print(f"\n{BOLD}{GREEN}Example 1: Simple title search{ENDC}")
    query = create_lens_query(
        query_type="match_phrase", 
        field="title", 
        value="machine learning",
        size=5
    )
    result = await query_lens_api(query)
    print_result(result)
    
    # 示例 2: 使用布林查詢
    print(f"\n{BOLD}{GREEN}Example 2: Boolean query{ENDC}")
    bool_query = {
        "must": [
            {"match": {"has_full_text": True}},
            {"range": {"year_published": {"gte": 2020, "lte": 2023}}}
        ],
        "should": [
            {"match_phrase": {"title": "artificial intelligence"}},
            {"match_phrase": {"abstract": "deep learning"}}
        ],
        "minimum_should_match": 1
    }
    query = create_lens_query(
        query_type="bool",
        value=bool_query,
        size=5,
        sort_by=[{"year_published": "desc"}]
    )
    result = await query_lens_api(query)
    print_result(result)
    
    # 示例 3: 使用投影（只包含特定欄位）
    print(f"\n{BOLD}{GREEN}Example 3: Using projection{ENDC}")
    query = create_lens_query(
        query_type="match",
        field="title",
        value="COVID-19",
        size=3,
        include_fields=["title", "authors.display_name", "year_published"]
    )
    result = await query_lens_api(query)
    print_result(result)

async def main():
    parser = ArgumentParser(description="Query the Lens API for scholarly works")
    parser.add_argument("--query", type=str, help="Search query string")
    parser.add_argument("--field", type=str, default="title", help="Field to search in")
    parser.add_argument("--type", type=str, default="match_phrase", help="Query type")
    parser.add_argument("--size", type=int, default=10, help="Number of results to return")
    parser.add_argument("--sort", type=str, help="Sort field (e.g., 'year_published:desc')")
    parser.add_argument("--include", type=str, help="Fields to include (comma-separated)")
    parser.add_argument("--exclude", type=str, help="Fields to exclude (comma-separated)")
    parser.add_argument("--min-score", type=float, help="Minimum score threshold")
    parser.add_argument("--from", type=int, dest="from_offset", help="Starting offset")
    parser.add_argument("--scroll", type=str, help="Scroll lifespan (e.g., '1m')")
    parser.add_argument("--scroll-id", type=str, help="Scroll ID for pagination")
    parser.add_argument("--output", type=str, default="human", choices=["human", "json"], help="Output format")
    parser.add_argument("--examples", action="store_true", help="Run example queries")
    parser.add_argument("--api-key", type=str, help="Lens API key")
    args = parser.parse_args()
    
    # 檢查 API KEY
    api_key = args.api_key or LENS_API_KEY
    if api_key == "YOUR_LENS_API_KEY":
        print(f"{RED}{BOLD}Error: Please set your Lens API key{ENDC}")
        print("You can set it by editing this script or using the --api-key argument")
        return
    
    # 運行示例查詢
    if args.examples:
        await run_example_queries()
        return
    
    # 解析排序參數
    sort_by = None
    if args.sort:
        try:
            parts = args.sort.split(":")
            field = parts[0]
            direction = parts[1] if len(parts) > 1 else "asc"
            sort_by = [{field: direction}]
        except Exception as e:
            print(f"{RED}{BOLD}Error parsing sort parameter: {e}{ENDC}")
    
    # 解析包含/排除欄位
    include_fields = args.include.split(",") if args.include else None
    exclude_fields = args.exclude.split(",") if args.exclude else None
    
    # 如果提供了滾動 ID，則使用滾動查詢
    if args.scroll_id:
        query = {
            "scroll_id": args.scroll_id,
            "scroll": args.scroll or "1m"
        }
    else:
        # 否則構建常規查詢
        if not args.query:
            print(f"{RED}{BOLD}Error: Query is required{ENDC}")
            return
        
        query = create_lens_query(
            query_type=args.type,
            field=args.field,
            value=args.query,
            sort_by=sort_by,
            size=args.size,
            include_fields=include_fields,
            exclude_fields=exclude_fields,
            min_score=args.min_score,
            from_offset=args.from_offset,
            scroll=args.scroll
        )
    
    # 執行查詢
    result = await query_lens_api(query, api_key)
    print_result(result, args.output)

if __name__ == "__main__":
    asyncio.run(main()) 