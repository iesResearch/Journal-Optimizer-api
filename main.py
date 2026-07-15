import os
import logging
import asyncio
import uvicorn
import subprocess
import signal
import sys
from fastapi import FastAPI, Depends
from fastapi.security import APIKeyHeader
from fastapi.middleware.cors import CORSMiddleware
# from elasticsearch import AsyncElasticsearch  # Elasticsearch 已停用
# from elasticsearch.exceptions import ConnectionError as ESConnectionError  # Elasticsearch 已停用
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

# 內部模組導入
from db import get_async_db  # , get_es_client  # Elasticsearch 已停用
# from scripts.create_index import check_and_create_index  # Elasticsearch 已停用
from models.year_2024.jo_abstract import JOMetaAbstractModel
# 路由導入 - 重新命名以避免衝突
from routers import get_external_link, get_all_excel_data, get_warning_journal
from routers import get_icr, get_springer_excel_data, get_elsevier_excel
from routers.year_2024 import indicators as indicators_2024, user, get_apc  # abstract_search  # Elasticsearch 已停用
# from routers.year_2024 import abstract_index_backup  # Elasticsearch 已停用
from routers.year_2024 import get_jf_description
# from routers.year_2024 import get_abstract_search_with_detail  # Elasticsearch 已停用
from routers.year_2024 import get_journal
from routers.year_2024 import get_search_abstract_history, get_jo_log, get_country_author
from lens_api.lens_api_router import router as lens_router

# 2025
from routers.year_2025 import indicators as indicators_2025
from routers.year_2025 import abstract_extraction
from routers.year_2025 import get_journal as get_journal_2025
# from routers.year_2025 import abstract_search as abstract_search_2025  # Elasticsearch 已停用
from routers.year_2025 import missing_journals
from routers.year_2025 import get_external_link as get_external_link_2025
from routers.year_2025 import get_international_collaboration_distribution
from routers.year_2025 import recalculate_international_collaboration_optimized
from routers.year_2025 import journal_publications
from routers.year_2025 import get_api_logs, ai_search_history
from routers.year_2025 import user as user_2025
from routers.year_2025 import analytics
# 環境配置
is_production = os.environ.get('ENVIRONMENT') == 'production'

# 定義API密鑰頭部安全方案
api_key_header = APIKeyHeader(name="Authorization", auto_error=False)

app = FastAPI(
    title="JO",
    description="JO API",
    version="1.0.0",
    openapi_version="3.0.2",
    root_path="/2025_api_jo" if is_production else ""
)

# 添加全局安全方案，使Swagger UI中顯示授權按鈕
app.swagger_ui_init_oauth = {
    "usePkceWithAuthorizationCodeGrant": True,
}

# 配置Swagger UI的授權 - 更新為支持兩種認證方式
app.openapi_components = {
    "securitySchemes": {
        "ApiKeyAuth": {
            "type": "apiKey",
            "in": "header",
            "name": "Authorization",
            "description": "直接輸入API金鑰"
        },
        "OAuth2": {
            "type": "oauth2",
            "flows": {
                "password": {
                    "tokenUrl": "/2025_api_jo/login" if is_production else "/login",
                    "scopes": {}
                }
            },
            "description": "用戶名密碼認證 (OAuth2)"
        }
    }
}

# 添加全局安全需求 - 更新為同時支持兩種認證方式
app.openapi_security = [
    {"ApiKeyAuth": []},
    {"OAuth2": []}
]

# 設置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# 啟用 Gzip 壓縮以減少數據傳輸大小
from fastapi.middleware.gzip import GZipMiddleware
app.add_middleware(GZipMiddleware, minimum_size=1000)

# 配置日誌
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ========== Elasticsearch 已停用 ==========
# es_available = False
# es_client = None

# AI 服务进程
ai_service_process = None

def start_ai_service():
    """启动 AI 服务 (Flask)"""
    global ai_service_process
    try:
        ai_service_path = os.path.join(os.path.dirname(__file__), "maiAgent_test", "api_server.py")
        
        if not os.path.exists(ai_service_path):
            logger.warning(f"AI service file not found: {ai_service_path}")
            return
        
        # 启动 AI 服务
        if is_production:
            # 生产环境：Linux 使用 nohup 后台运行
            if sys.platform != "win32":
                ai_service_process = subprocess.Popen(
                    ["nohup", sys.executable, ai_service_path],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    preexec_fn=os.setpgrp  # Linux: 创建新进程组
                )
            else:
                # Windows 生产环境
                ai_service_process = subprocess.Popen(
                    [sys.executable, ai_service_path],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
                )
        else:
            # 开发环境：直接运行
            ai_service_process = subprocess.Popen(
                [sys.executable, ai_service_path],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
        
        logger.info(f"AI Service started on port 5000 (PID: {ai_service_process.pid})")
    except Exception as e:
        logger.error(f"Failed to start AI service: {str(e)}")

def stop_ai_service():
    """停止 AI 服务"""
    global ai_service_process
    if ai_service_process:
        try:
            ai_service_process.terminate()
            ai_service_process.wait(timeout=5)
            logger.info("AI Service stopped")
        except subprocess.TimeoutExpired:
            ai_service_process.kill()
            logger.warning("AI Service killed (timeout)")
        except Exception as e:
            logger.error(f"Error stopping AI service: {str(e)}")

@app.on_event("startup")
async def startup_event():
    # global es_available, es_client  # Elasticsearch 已停用
    
    # ========== Elasticsearch 已停用 ==========
    # # 启动 Elasticsearch 客户端
    # try:
    #     es_client = await get_es_client()
    #     if es_client:
    #         es_available = True
    #         logger.info("Elasticsearch client initialized successfully")
    #     else:
    #         logger.warning("Elasticsearch is not available. Some features may be limited.")
    # except Exception as e:
    #     logger.warning(f"Failed to initialize Elasticsearch. Some features may be unavailable. Error: {str(e)}")
    
    # 启动 AI 服务
    start_ai_service()

@app.on_event("shutdown")
async def shutdown_event():
    # global es_client  # Elasticsearch 已停用
    
    # ========== Elasticsearch 已停用 ==========
    # # 关闭 Elasticsearch 客户端
    # if es_client:
    #     await es_client.close()
    #     logger.info("Elasticsearch client closed")
    
    # 停止 AI 服务
    stop_ai_service()

# ========== Elasticsearch 已停用 ==========
# # Elasticsearch 依赖
# async def get_es():
#     if es_available:
#         return es_client  # 直接返回客戶端實例
#     return None

# 2024 年度路由器組 - 移除 tags 參數
year_2024_routers = [
    get_jo_log.router,
    indicators_2024.router,
    user.router,
    # abstract_search.router,  # Elasticsearch 已停用
    # get_abstract_search_with_detail.router,  # Elasticsearch 已停用
    get_journal.router,
    get_search_abstract_history.router,
    get_country_author.router,
]

# 註冊 2024 年度路由器
for router in year_2024_routers:
    app.include_router(router, prefix="/2024")

# 本地開發環境限定的 2024 路由器
if not is_production:
    dev_2024_routers = [
        get_external_link.router,
        get_all_excel_data.router,
        get_warning_journal.router,
        get_icr.router,
        get_springer_excel_data.router,
        get_elsevier_excel.router,
        get_apc.router,
        get_jf_description.router,
        # abstract_index_backup.router,  # Elasticsearch 已停用
    ]
    
    for router in dev_2024_routers:
        app.include_router(router, prefix="/2024")

# 2025 年度路由器 - 移除 tags 參數
app.include_router(indicators_2025.router, prefix="/2025")
app.include_router(abstract_extraction.router, prefix="/2025")
app.include_router(get_journal_2025.router, prefix="/2025")
# app.include_router(abstract_search_2025.router, prefix="/2025")  # Elasticsearch 已停用
app.include_router(missing_journals.router, prefix="/2025")
app.include_router(get_external_link_2025.router, prefix="/2025")
app.include_router(get_international_collaboration_distribution.router, prefix="/2025")
app.include_router(recalculate_international_collaboration_optimized.router, prefix="/2025")
app.include_router(journal_publications.router, prefix="/2025")
app.include_router(get_api_logs.router, prefix="/2025")
app.include_router(ai_search_history.router, prefix="/2025")
app.include_router(analytics.router, prefix="/2025")
app.include_router(user_2025.router, prefix="/2025")
# 不需要年度前綴的路由器
app.include_router(lens_router)

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8786, reload=True)
