#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MaiAgent API 伺服器
提供 REST API 給前端使用

Author: AI Assistant
Date: 2024
"""

import os
import sys
from pathlib import Path
import threading
import psycopg
import logging
import requests

# 🔧 添加父目錄到路徑，以便導入 config 和 db
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))

from flask import Flask, request, jsonify, Response, g
from flask_cors import CORS
import json
import inspect
import time
import asyncio
import math
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import AsyncAdaptedQueuePool
from knowledge_base_chatbot import KnowledgeBaseChatbot
from auth_helper import get_user_id_from_request, verify_token_and_user  # verify_token_and_user 暫時未使用，但保留導入以便恢復
import config  # 🔧 使用統一的配置

# 🔧 配置 logger
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)  # 允許跨域請求


# ========== 輔助函數 ==========

def get_or_create_maiagent_contact(user_id: str):
    """
    檢查 DB 是否有 contact_id，若無則呼叫 MaiAgent API 建立並回寫 DB。
    """
    # 1. 基本檢查
    if not user_id or user_id == 'anonymous':
        logger.info("[MaiAgent] 跳過匿名用戶")
        return None
    
    # 加上連線逾時，避免卡住串流
    dsn = config.DB_2025_SYNC_URL
    
    user_data = None

    # 2. 查詢使用者資料 (注意這裡加上了 ::uuid 確保類型匹配)
    try:
        with psycopg.connect(dsn, connect_timeout=3) as conn:
            with conn.cursor() as cur:
                # 確保 user_id 是字串，並在 SQL 中轉型
                cur.execute(
                    "SELECT id, name, email, account, maiagent_contact_id, status FROM public.jo_meta_user WHERE id = %s::uuid",
                    (str(user_id),)
                )
                user_data = cur.fetchone()
    except Exception as e:
        logger.error(f"[MaiAgent DB Error] 查詢用戶失敗: {e}")
        return None

    if not user_data:
        logger.warning(f"[MaiAgent DB Warning] 資料庫找不到用戶 ID: {user_id}")
        return None

    # 解構資料
    db_uuid, name, email, account, existing_contact_id, status = user_data
    
    # 3. 如果已經有 ID，直接回傳
    if existing_contact_id:
        # logger.info(f"[MaiAgent] 用戶 {account} 已有 Contact ID: {existing_contact_id}")
        return existing_contact_id

    # 4. 準備呼叫 API
    logger.info(f"[MaiAgent API] 正在為用戶 {account} 建立聯絡人...")
    
    # 根據您提供的文檔 URL: https://api.maiagent.ai/api/docs/#/chats-contact
    # 正確的路徑應該是 /chats/contact
    
    payload = {
        "name": name or account,
        "email": email,
        # 可以放入 external_id 方便 MaiAgent 識別
        "external_id": str(db_uuid), 
        "metadata": {
            "system_user_id": str(db_uuid),
            "account": account,
            "status": status,
            "source": "api_integration"
        }
    }

    try:
        headers = {
            "Authorization": f"Bearer {API_KEY}", # 注意：大部分 MaiAgent API 使用 Bearer Token，若失敗請嘗試 "Api-Key {API_KEY}"
            "Content-Type": "application/json"
        }
        
        # 修正 API URL 路徑
        base_url = MAIAGENT_BASE_URL.rstrip('/')
        api_url = f"{base_url}/chats/contact" 
        
        logger.info(f"[MaiAgent API] POST {api_url}")
        
        response = requests.post(
            api_url, 
            json=payload, 
            headers=headers, 
            timeout=10
        )
        
        # 5. 處理 API 回應
        new_contact_id = None
        
        if response.status_code in [200, 201]:
            res_json = response.json()
            # 嘗試解析 ID (根據常見 API 結構)
            new_contact_id = res_json.get("id") or res_json.get("data", {}).get("id")
            
        elif response.status_code == 409:
            # 如果衝突 (已存在)，通常 API 會回傳該存在的聯絡人 ID 或需要我們去查詢
            logger.warning("[MaiAgent API] 聯絡人已存在 (409)，嘗試解析回傳內容...")
            res_json = response.json()
            # 有些 API 在 409 時會回傳既有的 ID
            new_contact_id = res_json.get("id") or res_json.get("data", {}).get("id")

        else:
            logger.error(f"[MaiAgent API Error] Status: {response.status_code}, Body: {response.text}")
            return None

        # 6. 寫回資料庫
        if new_contact_id:
            try:
                # 這裡不使用 autocommit，改用明確 commit 以確保交易完成
                with psycopg.connect(dsn, connect_timeout=3) as conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            UPDATE public.jo_meta_user 
                            SET maiagent_contact_id = %s, 
                                maiagent_synced_at = NOW() 
                            WHERE id = %s::uuid
                            """,
                            (new_contact_id, str(user_id))
                        )
                        # 檢查是否有任何行被更新
                        if cur.rowcount == 0:
                            logger.error(f"[MaiAgent DB Error] UPDATE 執行成功但沒有影響任何資料行。User ID 可能不匹配: {user_id}")
                        else:
                            conn.commit() # 重要：提交變更
                            logger.info(f"[MaiAgent Success] 資料庫已更新 Contact ID: {new_contact_id}")
                            return new_contact_id
            except Exception as db_e:
                logger.error(f"[MaiAgent DB Write Error] 更新失敗: {db_e}")
        else:
            logger.error(f"[MaiAgent API Error] 無法從回應中取得 ID。Response: {response.text}")

    except Exception as e:
        logger.error(f"[MaiAgent Critical Error] 流程失敗: {e}")

    return None


def get_chat_history_from_db(chat_id: str, limit: int = 5) -> list:
    """
    從資料庫讀取對話歷史，格式化為 Chatbot 能理解的列表
    """
    if not chat_id:
        return []
        
    try:
        dsn = config.DB_2025_SYNC_URL
        
        # 查詢最近的對話記錄 (按時間倒序取 N 筆，然後轉回正序)
        sql = """
            SELECT query, response_data 
            FROM jo_meta_ai_search_history 
            WHERE chat_id = %s 
            ORDER BY created_at DESC 
            LIMIT %s
        """
        
        history_messages = []
        
        with psycopg.connect(dsn, autocommit=True, connect_timeout=DB_CONNECT_TIMEOUT) as conn:
            with conn.cursor() as cur:
                cur.execute(sql, (chat_id, limit))
                rows = cur.fetchall()
                
                # 因為是倒序查詢，需要反轉回來，讓時間最早的在前面
                for row in reversed(rows):
                    user_query = row[0]
                    # response_data 可能是 JSON 字串或是 dict
                    response_data = row[1]
                    assistant_response = ""
                    
                    if isinstance(response_data, dict):
                        assistant_response = response_data.get('full_response', '')
                    elif isinstance(response_data, str):
                        try:
                            rd = json.loads(response_data)
                            assistant_response = rd.get('full_response', '')
                        except:
                            pass
                            
                    if user_query and assistant_response:
                        # 轉換為 Chatbot 類別需要的格式
                        history_messages.append({"role": "user", "content": user_query})
                        history_messages.append({"role": "assistant", "content": assistant_response})
                        
        return history_messages
        
    except Exception as e:
        logger.error(f"讀取歷史失敗: {e}")
        return []
        
def get_client_ip() -> str:
    """
    獲取客戶端 IP 地址，支持代理
    
    Returns:
        str: IP 地址，如果無法獲取則返回 '0.0.0.0'
    """
    # 嘗試從 X-Forwarded-For header 獲取（如果通過代理）
    if request.headers.get('X-Forwarded-For'):
        ip = request.headers.get('X-Forwarded-For').split(',')[0].strip()
        return ip
    
    # 嘗試從 X-Real-IP header 獲取
    if request.headers.get('X-Real-IP'):
        return request.headers.get('X-Real-IP')
    
    # 直接從 request 獲取
    if request.remote_addr:
        return request.remote_addr
    
    # 默認值（防止 None 導致數據庫錯誤）
    return '0.0.0.0'


def get_user_permission(user_id: str) -> str:
    """
    從資料庫獲取用戶的 permission
    
    Args:
        user_id: 用戶 ID (UUID 字符串)
        
    Returns:
        str: 用戶的 permission，如果用戶不存在則返回 None
    """
    if not user_id or user_id == 'anonymous':
        return None
    
    try:
        dsn = config.DB_2025_SYNC_URL
        
        with psycopg.connect(dsn, autocommit=True, connect_timeout=DB_CONNECT_TIMEOUT) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT permission FROM jo_meta_user WHERE id = %s AND status = 'InService'",
                    (user_id,)
                )
                result = cur.fetchone()
                
                if result:
                    return result[0]
                else:
                    return None
                    
    except Exception as e:
        logger.error(f"獲取用戶 permission 時發生錯誤: {e}")
        return None


def check_usage_limit(user_id: str, client_ip: str):
    """
    檢查用戶是否超過使用量限制
    
    Args:
        user_id: 用戶 ID
        client_ip: 客戶端 IP 地址
        
    Returns:
        tuple: (is_allowed, error_message, current_usage, limit)
            - is_allowed: 是否允許使用
            - error_message: 錯誤訊息（如果超過限制）
            - current_usage: 當前使用次數
            - limit: 限制次數
    """
    if not user_id or user_id == 'anonymous':
        # 匿名用戶：基於IP限制，每日20次
        limit = ANONYMOUS_IP_DAILY_LIMIT
        query_sql = """
            SELECT COUNT(*) 
            FROM jo_meta_ai_search_history 
            WHERE user_id = 'anonymous' AND ip_address = %s
            AND created_at >= NOW() - INTERVAL '24 hours'
        """
        query_params = (client_ip,)
        
        try:
            dsn = config.DB_2025_SYNC_URL
            
            with psycopg.connect(dsn, autocommit=True, connect_timeout=DB_CONNECT_TIMEOUT) as conn:
                with conn.cursor() as cur:
                    cur.execute(query_sql, query_params)
                    current_usage = cur.fetchone()[0] or 0
                    
                    if current_usage >= limit:
                        return False, f"Anonymous user (IP) daily usage limit reached ({limit} times). Please login or try again tomorrow.", current_usage, limit
                    
                    return True, None, current_usage, limit
        except Exception as e:
            logger.error(f"檢查匿名用戶使用量限制時發生錯誤: {e}")
            # 發生錯誤時，為了不影響正常使用，允許通過（可以根據需求調整）
            return True, None, 0, 0
    
    try:
        # 獲取用戶 permission
        permission = get_user_permission(user_id)
        if not permission:
            # 用戶不存在，不允許使用
            return False, "User does not exist or account status is not InService", 0, 0
        
        # 判斷是否為試用帳號
        is_trial_account = permission.lower() in [p.lower() for p in TRIAL_ACCOUNT_PERMISSIONS]
        
        # 設置限制
        if is_trial_account:
            limit = FREE_ACCOUNT_AI_DAILY_LIMIT
            # 試用帳號：檢查帳號+IP 組合在過去24小時內的使用次數
            query_sql = """
                SELECT COUNT(*) 
                FROM jo_meta_ai_search_history 
                WHERE user_id = %s AND ip_address = %s
                AND created_at >= NOW() - INTERVAL '24 hours'
            """
            query_params = (user_id, client_ip)
        else:
            limit = PAID_ACCOUNT_AI_DAILY_LIMIT
            # 非試用帳號：檢查帳號在過去24小時內的使用次數
            query_sql = """
                SELECT COUNT(*) 
                FROM jo_meta_ai_search_history 
                WHERE user_id = %s
                AND created_at >= NOW() - INTERVAL '24 hours'
            """
            query_params = (user_id,)
        
        # 查詢過去24小時內的使用次數
        dsn = config.DB_2025_SYNC_URL
        
        with psycopg.connect(dsn, autocommit=True, connect_timeout=DB_CONNECT_TIMEOUT) as conn:
            with conn.cursor() as cur:
                cur.execute(query_sql, query_params)
                current_usage = cur.fetchone()[0] or 0
                
                if current_usage >= limit:
                    account_type = "Trial account" if is_trial_account else "Account"
                    return False, f"{account_type} daily usage limit reached ({limit} times). Please try again tomorrow.", current_usage, limit
                
                return True, None, current_usage, limit
                
    except Exception as e:
        logger.error(f"檢查使用量限制時發生錯誤: {e}")
        # 發生錯誤時，為了不影響正常使用，允許通過（可以根據需求調整）
        return True, None, 0, 0


def get_usage_info(user_id: str, client_ip: str):
    """
    獲取用戶使用量信息（不檢查限制，僅返回信息）
    
    Args:
        user_id: 用戶 ID
        client_ip: 客戶端 IP 地址
        
    Returns:
        dict: {
            'is_trial_account': bool,
            'current_usage': int,
            'limit': int,
            'remaining': int,
            'account_type': str,
            'user_exists': bool
        }
    """
    if not user_id or user_id == 'anonymous':
        # 匿名用戶：基於IP限制，每日20次
        limit = ANONYMOUS_IP_DAILY_LIMIT
        query_sql = """
            SELECT COUNT(*) 
            FROM jo_meta_ai_search_history 
            WHERE user_id = 'anonymous' AND ip_address = %s
            AND created_at >= NOW() - INTERVAL '24 hours'
        """
        query_params = (client_ip,)
        
        try:
            dsn = config.DB_2025_SYNC_URL
            
            with psycopg.connect(dsn, autocommit=True, connect_timeout=DB_CONNECT_TIMEOUT) as conn:
                with conn.cursor() as cur:
                    cur.execute(query_sql, query_params)
                    current_usage = cur.fetchone()[0] or 0
                    
                    remaining = max(0, limit - current_usage)
                    
                    return {
                        'is_trial_account': False,
                        'current_usage': current_usage,
                        'limit': limit,
                        'remaining': remaining,
                        'account_type': 'Anonymous User',
                        'user_exists': False,
                        'permission': None
                    }
        except Exception as e:
            logger.error(f"獲取匿名用戶使用量信息時發生錯誤: {e}")
            return {
                'is_trial_account': False,
                'current_usage': 0,
                'limit': limit,
                'remaining': 0,
                'account_type': 'anonymous',
                'user_exists': False,
                'permission': None,
                'error': str(e)
            }
    
    try:
        # 獲取用戶 permission
        permission = get_user_permission(user_id)
        if not permission:
            return {
                'is_trial_account': False,
                'current_usage': 0,
                'limit': 0,
                'remaining': 0,
                'account_type': 'unknown',
                'user_exists': False
            }
        
        # 判斷是否為試用帳號
        is_trial_account = permission.lower() in [p.lower() for p in TRIAL_ACCOUNT_PERMISSIONS]
        
        # 設置限制
        if is_trial_account:
            limit = FREE_ACCOUNT_AI_DAILY_LIMIT
            # 試用帳號：檢查帳號+IP 組合在過去24小時內的使用次數
            query_sql = """
                SELECT COUNT(*) 
                FROM jo_meta_ai_search_history 
                WHERE user_id = %s AND ip_address = %s
                AND created_at >= NOW() - INTERVAL '24 hours'
            """
            query_params = (user_id, client_ip)
        else:
            limit = PAID_ACCOUNT_AI_DAILY_LIMIT
            # 非試用帳號：檢查帳號在過去24小時內的使用次數
            query_sql = """
                SELECT COUNT(*) 
                FROM jo_meta_ai_search_history 
                WHERE user_id = %s
                AND created_at >= NOW() - INTERVAL '24 hours'
            """
            query_params = (user_id,)
        
        # 查詢過去24小時內的使用次數
        dsn = config.DB_2025_SYNC_URL
        
        with psycopg.connect(dsn, autocommit=True, connect_timeout=DB_CONNECT_TIMEOUT) as conn:
            with conn.cursor() as cur:
                cur.execute(query_sql, query_params)
                current_usage = cur.fetchone()[0] or 0
                
                remaining = max(0, limit - current_usage)
                account_type = "Trial Account" if is_trial_account else "Paid Account"
                
                return {
                    'is_trial_account': is_trial_account,
                    'current_usage': current_usage,
                    'limit': limit,
                    'remaining': remaining,
                    'account_type': account_type,
                    'user_exists': True,
                    'permission': permission
                }
                
    except Exception as e:
        logger.error(f"獲取使用量信息時發生錯誤: {e}")
        return {
            'is_trial_account': False,
            'current_usage': 0,
            'limit': 0,
            'remaining': 0,
            'account_type': 'error',
            'user_exists': False,
            'error': str(e)
        }


# ========== 資料庫配置（使用 config.py 中的統一配置）==========
# 🔧 使用 config.py 中的 2025 資料庫配置
DATABASE_URL = config.DB_2025_URL
DISABLE_DB_LOGGING = os.environ.get("DISABLE_DB_LOGGING", "false").lower() == "true"

# 🔧 添加資料庫連線重試和錯誤處理
async_engine = None
async_session_maker = None

def init_database():
    """初始化資料庫連線（使用與 db.py 相同的配置）"""
    if DISABLE_DB_LOGGING:
        print("ℹ️  DISABLE_DB_LOGGING=true，跳過資料庫初始化與日誌寫入")
        return False
    global async_engine, async_session_maker
    try:
        async_engine = create_async_engine(
            DATABASE_URL,
            echo=False,
            pool_timeout=30,
            pool_size=20,
            max_overflow=50,
            poolclass=AsyncAdaptedQueuePool,
            pool_pre_ping=True,  # 🔧 啟用連線健康檢查
            pool_recycle=3600,   # 🔧 每小時回收連線
        )
        async_session_maker = sessionmaker(
            async_engine,
            class_=AsyncSession,
            expire_on_commit=False
        )
        print("✅ 資料庫連線初始化成功（使用 2025 資料庫）")
        print(f"   Host: {config.DB_2025_HOST}:{config.DB_2025_PORT}")
        print(f"   Database: {config.DB_2025_NAME}")
        return True
    except Exception as e:
        print(f"❌ 資料庫連線初始化失敗: {e}")
        print(f"   DATABASE_URL: postgresql+asyncpg://{config.DB_2025_USER}:***@{config.DB_2025_HOST}:{config.DB_2025_PORT}/{config.DB_2025_NAME}")
        print("   ⚠️  將在無資料庫模式下運行（不記錄日誌）")
        return False

# 啟動時初始化資料庫
DB_AVAILABLE = init_database()


# 🔧 修復 2: 改進非同步日誌記錄函數（獨立執行）
async def log_to_database_async(log_data: dict, log_type: str = 'api'):
    """
    非同步記錄日誌到資料庫
    
    Args:
        log_data: 日誌數據字典
        log_type: 日誌類型 ('api' 或 'search')
    """
    if DISABLE_DB_LOGGING or not DB_AVAILABLE or not async_session_maker:
        print(f"[LOG] 資料庫不可用，跳過 {log_type} 日誌記錄")
        return
    
    async with async_session_maker() as session:
        try:
            from sqlalchemy import text
            
            if log_type == 'api':
                query = text("""
                    INSERT INTO jo_meta_api_logs 
                    (endpoint, method, status_code, response_time, user_agent, 
                     ip_address, query_params, issn, keywords, user_id, response_data)
                    VALUES 
                    (:endpoint, :method, :status_code, :response_time, :user_agent,
                     :ip_address, :query_params, :issn, :keywords, :user_id, :response_data)
                """)
            else:  # search
                import uuid
                log_data['id'] = str(uuid.uuid4())
                
                # 🔧 處理 response_data：如果是 dict 則轉換為 JSON 字符串
                response_data = log_data.get('response_data')
                if isinstance(response_data, dict):
                    log_data['response_data'] = json.dumps(response_data)
                elif response_data is None:
                    log_data['response_data'] = None
                # 如果已經是字符串，保持不變
                
                # 🔧 處理 issn_list：確保是 JSON 格式
                issn_list = log_data.get('issn_list', [])
                if isinstance(issn_list, list):
                    log_data['issn_list'] = json.dumps(issn_list)
                elif issn_list is None:
                    log_data['issn_list'] = json.dumps([])
                # 如果已經是字符串，保持不變
                
                query = text("""
                    INSERT INTO jo_meta_ai_search_history 
                    (id, user_id, query, result_count, search_params, ip_address, chat_id, response_data, issn_list)
                    VALUES 
                    (:id, :user_id, :query, :result_count, :search_params, :ip_address, :chat_id, :response_data::jsonb, :issn_list::jsonb)
                """)
            
            await session.execute(query, log_data)
            await session.commit()
            
        except Exception as e:
            print(f"[LOG] ❌ 記錄 {log_type} 日誌失敗: {e}")
            await session.rollback()


def run_async_task(coro):
    """
    🔧 修復 3: 在新執行緒中運行非同步任務（避免阻塞）
    """
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(coro)
        loop.close()
    except Exception as e:
        print(f"[ASYNC] 執行非同步任務時出錯: {e}")


# ========== 配置區 ==========
API_KEY = os.environ.get("MAIAGENT_API_KEY", "")
CHATBOT_ID = os.environ.get("MAIAGENT_CHATBOT_ID", "")
KNOWLEDGE_BASE_ID = os.environ.get("MAIAGENT_KB_ID", "")
MAIAGENT_BASE_URL = os.environ.get("MAIAGENT_BASE_URL", "https://api.maiagent.ai/api")
DB_CONNECT_TIMEOUT = int(os.environ.get("DB_CONNECT_TIMEOUT", "3"))

# 檔案 ID 列表
FILE_IDS = None  # 查詢整個知識庫

# 選擇模式：單一或多知識庫
USE_MULTIPLE_KB = False

# ========== 使用量限制配置 ==========
# 試用帳號的 permission 值（可配置）
TRIAL_ACCOUNT_PERMISSIONS = ['guest']  # 可以添加其他視為試用帳號的 permission 值
# 試用帳號每日限制（帳號+IP 組合）
FREE_ACCOUNT_AI_DAILY_LIMIT = 3
# 非試用帳號每日限制（僅帳號）
PAID_ACCOUNT_AI_DAILY_LIMIT = 50
# 匿名用戶每日限制（僅IP）
ANONYMOUS_IP_DAILY_LIMIT = 100

# ========== System Prompt 配置 ==========
SYSTEM_PROMPT = """You are a professional document assistant.

CRITICAL LANGUAGE RULE:
- ALWAYS respond in the EXACT SAME LANGUAGE as the user's question
- If the question is in English → Answer in English
- If the question is in Chinese → Answer in Chinese
- DO NOT mix languages or translate the question

Other rules:
1. Use knowledge base documents to answer questions
2. Provide complete information if found in documents
3. Only say "No information found" if truly not in documents
4. Keep answers clear and well-organized"""

if USE_MULTIPLE_KB:
    knowledge_bases = [
        {
            "knowledgeBaseId": "知識庫ID_1",
            "chatbotFileIds": ["檔案ID_1", "檔案ID_2"],
            "faqIds": [],
            "hasUserSelectedAll": "False"
        },
    ]
    
    chatbot = KnowledgeBaseChatbot(
        api_key=API_KEY,
        chatbot_id=CHATBOT_ID,
        knowledge_bases=knowledge_bases,
        system_prompt=SYSTEM_PROMPT
    )
else:
    chatbot = KnowledgeBaseChatbot(
        api_key=API_KEY,
        chatbot_id=CHATBOT_ID,
        knowledge_base_id=KNOWLEDGE_BASE_ID,
        default_file_ids=FILE_IDS,
        system_prompt=SYSTEM_PROMPT
    )


# ========== 日志记录中间件 ==========
@app.before_request
def before_request():
    """记录请求开始时间和資訊"""
    g.start_time = time.time()
    # 🔧 修復 4: 在請求開始時就捕獲必要資訊（避免上下文問題）
    g.client_ip = get_client_ip()
    g.user_agent = request.headers.get('User-Agent')
    g.endpoint = request.path
    g.method = request.method


@app.after_request
def after_request(response):
    """记录API调用日志"""
    # 跳过健康检查端点
    if request.path == '/api/health':
        return response
    if DISABLE_DB_LOGGING:
        return response
    
    try:
        # 计算响应时间
        response_time = time.time() - g.get('start_time', time.time())
        
        # 🔧 修復 5: 使用 g 對象中預先存儲的資訊
        query_params = dict(request.args) if request.args else None
        keywords = request.json.get('question') if request.is_json and request.json else None
        
        log_data = {
            'endpoint': g.endpoint,
            'method': g.method,
            'status_code': response.status_code,
            'response_time': response_time,
            'user_agent': g.user_agent,
            'ip_address': g.client_ip,
            'query_params': query_params,
            'issn': None,
            'keywords': keywords,
            'user_id': None,
            'response_data': None
        }
        
        # 🔧 修復 6: 在背景執行緒中非同步記錄
        thread = threading.Thread(
            target=run_async_task,
            args=(log_to_database_async(log_data, 'api'),)
        )
        thread.daemon = True
        thread.start()
    
    except Exception as e:
        print(f"[LOG] after_request 錯誤: {e}")
    
    return response


@app.route('/api/health', methods=['GET'])
def health_check():
    """健康檢查"""
    return jsonify({
        "status": "ok",
        "message": "API 伺服器運行中",
        "database": "connected" if DB_AVAILABLE else "disconnected"
    })


@app.route('/api/query', methods=['POST'])
def query():
    """
    非串流查詢 API - 支援對話歷史
    """
    try:
        data = request.get_json()
        
        if not data or 'question' not in data:
            return jsonify({
                "status": "error",
                "message": "缺少 question 參數"
            }), 400
        
        question = data['question']
        chat_id = data.get('chat_id', None)
        user_id = get_user_id_from_request()
        client_ip = g.client_ip
        file_ids = data.get('file_ids', None)
        custom_prompt = data.get('custom_prompt', None)
        save_history = data.get('save_history', True)
        
        # 🔧 檢查使用量限制
        is_allowed, error_message, current_usage, limit = check_usage_limit(user_id, client_ip)
        if not is_allowed:
            return jsonify({
                "status": "error",
                "message": error_message,
                "error_code": "USAGE_LIMIT_EXCEEDED",
                "current_usage": current_usage,
                "limit": limit
            }), 429  # 429 Too Many Requests
        
        # 查詢
        response = chatbot.query_non_stream(
            message=question,
            chat_id=chat_id,
            file_ids=file_ids,
            custom_prompt=custom_prompt,
            save_history=save_history
        )
        
        # 🔧 修復 7: 記錄搜索歷史（使用背景執行緒）
        if response.get('status') == 'success' and DB_AVAILABLE:
            # 🔧 分開保存：issn_list 保存到 issn_list 字段，full_response 保存到 response_data
            issn_list = response.get('issn_list', [])
            response_data = {
                'full_response': response.get('full_response', '')
            }
            
            search_record = {
                'user_id': user_id,
                'query': question,
                'result_count': len(issn_list),
                'search_params': json.dumps({
                    'size': len(issn_list),
                    'search_type': 'ai_query'
                }),
                'ip_address': g.client_ip,
                'chat_id': response.get('chat_id'),
                'issn_list': issn_list,  # 🔧 保存到 issn_list 字段
                'response_data': response_data  # 🔧 只保存 full_response
            }
            
            thread = threading.Thread(
                target=run_async_task,
                args=(log_to_database_async(search_record, 'search'),)
            )
            thread.daemon = True
            thread.start()
        
        return jsonify(response)
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500


@app.route('/api/query/stream', methods=['POST'])
def query_stream():
    """
    串流查詢 API - 使用 MaiAgent 原生對話管理
    """
    try:
        user_id = get_user_id_from_request()
        data = request.get_json()
        
        if not data or 'question' not in data:
            return jsonify({
                "status": "error",
                "message": "缺少 question 參數"
            }), 400
        
        question = data['question']
        conversation_id = data.get('conversation_id', None)  # 🔧 改用 conversation_id
        client_ip = g.client_ip
        file_ids = data.get('file_ids', None)
        custom_prompt = data.get('custom_prompt', None)
        save_history = data.get('save_history', True)
        
        # =====================================================
        # 🚀 取得/建立 Contact ID；允許跳過以避免卡住
        # 1) 若設定 SKIP_CONTACT_SYNC=true 則直接略過
        # 2) 若查詢/建立失敗也不阻塞，改用 None
        # =====================================================
        maiagent_contact_id = None
        if os.environ.get("SKIP_CONTACT_SYNC", "false").lower() != "true":
            try:
                maiagent_contact_id = get_or_create_maiagent_contact(user_id)
            except Exception:
                logger.exception("[STREAM] 取得/建立 Contact 失敗，將改用 None 繼續")
        else:
            logger.info("[STREAM] SKIP_CONTACT_SYNC=true，跳過 Contact 同步")
        # =====================================================
        
        # 檢查使用量限制
        is_allowed, error_message, current_usage, limit = check_usage_limit(user_id, client_ip)
        if not is_allowed:
            def error_generate():
                error_data = {
                    "status": "error",
                    "content": error_message,
                    "error_code": "USAGE_LIMIT_EXCEEDED",
                    "current_usage": current_usage,
                    "limit": limit,
                    "done": True,
                    "error": True
                }
                yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"
            
            return Response(
                error_generate(),
                mimetype='text/event-stream',
                headers={
                    'Cache-Control': 'no-cache',
                    'X-Accel-Buffering': 'no'
                },
                status=429
            )
        
        usage_info = get_usage_info(user_id, client_ip)
        
        print(f"[STREAM] Question: {question[:50]}...")
        print(f"[STREAM] User ID: {user_id}")
        print(f"[STREAM] Conversation ID: {conversation_id}")
        print(f"[STREAM] Contact ID: {maiagent_contact_id}")  # Debug 用
        
        def generate():
            final_response = None
            returned_conversation_id = None  # 🔧 保存返回的 conversation_id
            
            try:
                # 先發送使用量信息
                usage_chunk = {
                    "type": "usage_info",
                    "limit": usage_info.get('limit', 0),
                    "permission": usage_info.get('permission'),
                    "remaining": usage_info.get('remaining', 0),
                    "current_usage": usage_info.get('current_usage', 0),
                    "account_type": usage_info.get('account_type', ''),
                    "is_trial_account": usage_info.get('is_trial_account', False)
                }
                yield f"data: {json.dumps(usage_chunk, ensure_ascii=False)}\n\n"
                
                # 🔧 動態適配不同版本的 query_stream 參數，避免遠端環境不接受 conversation_id/contact_id
                qs_sig = inspect.signature(chatbot.query_stream)
                qs_params = set(qs_sig.parameters.keys())

                qs_kwargs = {
                    "message": question,
                }
                if "conversation_id" in qs_params:
                    qs_kwargs["conversation_id"] = conversation_id
                elif "chat_id" in qs_params:
                    qs_kwargs["chat_id"] = conversation_id

                if "contact_id" in qs_params:
                    qs_kwargs["contact_id"] = maiagent_contact_id

                if "file_ids" in qs_params:
                    qs_kwargs["file_ids"] = file_ids

                if "custom_prompt" in qs_params:
                    qs_kwargs["custom_prompt"] = custom_prompt

                if "save_history" in qs_params:
                    qs_kwargs["save_history"] = save_history

                for chunk in chatbot.query_stream(**qs_kwargs):
                    # 🔧 記錄返回的 conversation_id
                    if chunk.get('conversation_id'):
                        returned_conversation_id = chunk['conversation_id']
                    
                    if chunk.get('done'):
                        chunk['limit'] = usage_info.get('limit', 0)
                        chunk['permission'] = usage_info.get('permission')
                        chunk['remaining'] = usage_info.get('remaining', 0)
                        chunk['current_usage'] = usage_info.get('current_usage', 0)
                        chunk['account_type'] = usage_info.get('account_type', '')
                        chunk['is_trial_account'] = usage_info.get('is_trial_account', False)
                        final_response = chunk
                    
                    yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
                    
                    if chunk.get('done'):
                        break
            except Exception as e:
                error_data = {
                    "status": "error",
                    "content": str(e),
                    "done": True,
                    "error": True
                }
                yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"
            
            # 保存到資料庫
            if final_response and final_response.get('status') == 'success' and DB_AVAILABLE and save_history:
                issn_list = final_response.get('issn_list', [])
                response_data = {
                    'full_response': final_response.get('full_response', '')
                }
                
                search_record = {
                    'user_id': user_id,
                    'query': question,
                    'result_count': len(issn_list),
                    'search_params': json.dumps({
                        'size': len(issn_list),
                        'search_type': 'ai_query_stream'
                    }),
                    'ip_address': client_ip,
                    'chat_id': returned_conversation_id,  # 🔧 使用 MaiAgent 的 conversation_id
                    'issn_list': issn_list,
                    'response_data': response_data
                }
                
                def _bg_sync_log(record):
                    try:
                        dsn = config.DB_2025_SYNC_URL
                        with psycopg.connect(dsn, autocommit=True, connect_timeout=DB_CONNECT_TIMEOUT) as conn:
                            with conn.cursor() as cur:
                                response_data = record.get('response_data')
                                if isinstance(response_data, dict):
                                    response_data_json = json.dumps(response_data)
                                elif response_data is None:
                                    response_data_json = None
                                else:
                                    response_data_json = response_data
                                
                                issn_list = record.get('issn_list', [])
                                if isinstance(issn_list, list):
                                    issn_list_json = json.dumps(issn_list)
                                elif issn_list is None:
                                    issn_list_json = json.dumps([])
                                else:
                                    issn_list_json = issn_list
                                
                                cur.execute(
                                    "INSERT INTO jo_meta_ai_search_history (user_id, query, result_count, search_params, ip_address, chat_id, response_data, issn_list, created_at) VALUES (%s,%s,%s,%s,%s,%s,%s::jsonb,%s::jsonb,NOW())",
                                    (
                                        record.get('user_id'),
                                        record.get('query'),
                                        record.get('result_count'),
                                        record.get('search_params'),
                                        record.get('ip_address'),
                                        record.get('chat_id'),
                                        response_data_json,
                                        issn_list_json,
                                    )
                                )
                    except Exception:
                        logger.exception("sync bg log failed")

                thread = threading.Thread(target=_bg_sync_log, args=(search_record,), daemon=True)
                thread.start()
        
        return Response(
            generate(),
            mimetype='text/event-stream',
            headers={
                'Cache-Control': 'no-cache',
                'X-Accel-Buffering': 'no'
            }
        )
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500


@app.route('/api/search-history', methods=['GET'])
def get_search_history():
    """
    查詢 AI 搜索歷史記錄
    
    ⚠️ 暫時關閉身份驗證（開發測試用）
    
    Query Parameters:
    - page: 頁碼（從 1 開始，默認 1）
    - page_size: 每頁記錄數（默認 20，最大 100）
    
    Response Schema:
    {
        "items": [
            {
                "id": "uuid",
                "user_id": "string",
                "query": "string",
                "timestamp": "ISO 8601 string",
                "result_count": 0,
                "search_params": {
                    "size": 0,
                    "search_type": "string"
                },
                "ip_address": "string",
                "full_response": "string",
                "issn_list": ["issn1", "issn2", ...]
            }
        ],
        "total": 0,
        "page": 1,
        "page_size": 20,
        "total_pages": 0
    }
    """
    try:
        # 🔒 身份驗證：驗證 token 和用戶（暫時註解）
        is_valid, user_id, error_message = verify_token_and_user()
        if not is_valid:
            return jsonify({
                "status": "error",
                "message": f"身份驗證失敗: {error_message}",
                "error_code": "AUTHENTICATION_REQUIRED"
            }), 401
        
        # ⚠️ 暫時使用 get_user_id_from_request() 作為後備（沒有 token 時返回 'anonymous'）
        user_id = get_user_id_from_request()
        
        # 獲取分頁參數
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)
        
        # 驗證參數
        if page < 1:
            page = 1
        if page_size < 1:
            page_size = 20
        if page_size > 100:
            page_size = 100
        
        # 構建數據庫連接字符串
        dsn = config.DB_2025_SYNC_URL
        
        with psycopg.connect(dsn, autocommit=True) as conn:
            with conn.cursor() as cur:
                # 1. 獲取總數（只查詢當前用戶的記錄）
                cur.execute(
                    "SELECT COUNT(*) FROM jo_meta_ai_search_history WHERE user_id = %s",
                    (user_id,)
                )
                total = cur.fetchone()[0] or 0
                
                # 2. 計算總頁數
                total_pages = math.ceil(total / page_size) if total > 0 else 0
                
                # 3. 分頁查詢（按時間倒序）
                offset = (page - 1) * page_size
                cur.execute(
                    """
                    SELECT id, user_id, query, timestamp, result_count, search_params, ip_address, response_data, issn_list
                    FROM jo_meta_ai_search_history
                    WHERE user_id = %s
                    ORDER BY timestamp DESC
                    LIMIT %s OFFSET %s
                    """,
                    (user_id, page_size, offset)
                )
                
                records = cur.fetchall()
                
                # 4. 構建響應數據
                items = []
                for record in records:
                    record_id, record_user_id, query, timestamp, result_count, search_params, ip_address, response_data, issn_list = record
                    
                    # 解析 search_params (JSONB)
                    if search_params and isinstance(search_params, dict):
                        search_params_obj = {
                            "size": search_params.get('size', 0),
                            "search_type": search_params.get('search_type', 'ai_query')
                        }
                    else:
                        search_params_obj = {
                            "size": result_count or 0,
                            "search_type": "ai_query"
                        }
                    
                    # 解析 response_data (JSONB) 提取 full_response
                    full_response = ""
                    if response_data and isinstance(response_data, dict):
                        full_response = response_data.get('full_response', '')
                    elif isinstance(response_data, str):
                        try:
                            response_data_dict = json.loads(response_data)
                            full_response = response_data_dict.get('full_response', '')
                        except:
                            full_response = ""
                    
                    # 解析 issn_list (JSONB)
                    issn_list_array = []
                    if issn_list:
                        if isinstance(issn_list, list):
                            issn_list_array = issn_list
                        elif isinstance(issn_list, str):
                            try:
                                issn_list_array = json.loads(issn_list)
                            except:
                                issn_list_array = []
                    
                    # 格式化時間戳（PostgreSQL timestamp 返回 datetime 對象）
                    if timestamp:
                        if hasattr(timestamp, 'isoformat'):
                            timestamp_str = timestamp.isoformat()
                        else:
                            timestamp_str = str(timestamp)
                    else:
                        timestamp_str = ""
                    
                    items.append({
                        "id": str(record_id),
                        "user_id": record_user_id or "",
                        "query": query or "",
                        "timestamp": timestamp_str,
                        "result_count": result_count or 0,
                        "search_params": search_params_obj,
                        "ip_address": ip_address or "",
                        "full_response": full_response,  # 🔧 添加 full_response
                        "issn_list": issn_list_array  # 🔧 添加 issn_list
                    })
                
                return jsonify({
                    "items": items,
                    "total": total,
                    "page": page,
                    "page_size": page_size,
                    "total_pages": total_pages
                })
                
    except Exception as e:
        logger.exception("查詢搜索歷史失敗: %s", e)
        return jsonify({
            "status": "error",
            "message": f"查詢搜索歷史失敗: {str(e)}"
        }), 500


@app.route('/api/usage/remaining', methods=['GET'])
def get_remaining_usage():
    """
    查詢當前用戶和IP的剩餘使用次數
    
    支持多種方式獲取用戶ID（按優先順序）:
    1. Query Parameter: user_id
    2. Authorization Header: Bearer <token> (JWT token，會自動解析 user_id)
    3. X-User-Id Header
    4. Request Body: user_id (POST 請求)
    
    Query Parameters (可選):
    - user_id: 指定用戶 ID（如果不提供，則從 token 或請求中獲取）
    - ip: 指定 IP 地址（如果不提供，則從請求中獲取）
    
    Headers (可選):
    - Authorization: Bearer <token> - JWT token，會自動解析 user_id
    - X-User-Id: 用戶 ID
    
    Response Schema:
    {
        "status": "success",
        "data": {
            "user_id": "string",
            "ip_address": "string",
            "is_trial_account": bool,
            "current_usage": int,
            "limit": int,
            "remaining": int,
            "account_type": "string",
            "user_exists": bool,
            "permission": "string"
        }
    }
    """
    try:
        # 獲取用戶 ID（優先使用查詢參數，否則從請求中獲取）
        user_id = request.args.get('user_id') or get_user_id_from_request()
        
        # 獲取 IP 地址（優先使用查詢參數，否則從請求中獲取）
        client_ip = request.args.get('ip') or g.client_ip
        
        # 獲取使用量信息
        usage_info = get_usage_info(user_id, client_ip)
        
        return jsonify({
            "status": "success",
            "data": {
                "user_id": user_id,
                "ip_address": client_ip,
                **usage_info
            }
        })
        
    except Exception as e:
        logger.exception("查詢剩餘使用次數失敗: %s", e)
        return jsonify({
            "status": "error",
            "message": f"查詢剩餘使用次數失敗: {str(e)}"
        }), 500


@app.route('/api/files', methods=['GET'])
def list_files():
    """列出知識庫檔案"""
    try:
        files = chatbot.list_knowledge_base_files()
        
        return jsonify({
            "status": "success",
            "files": files
        })
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500


@app.route('/api/config', methods=['GET'])
def get_config():
    """取得目前配置資訊"""
    try:
        config = {
            "mode": "multiple" if USE_MULTIPLE_KB else "single",
            "database_status": "connected" if DB_AVAILABLE else "disconnected"
        }
        
        if USE_MULTIPLE_KB:
            config["knowledge_bases_count"] = len(chatbot.knowledge_bases)
        else:
            config["knowledge_base_id"] = chatbot.knowledge_base_id
            config["file_count"] = len(chatbot.default_file_ids)
        
        return jsonify({
            "status": "success",
            "config": config
        })
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500


# ========== 對話管理 API ==========

@app.route('/api/conversations/create', methods=['POST'])
def create_conversation():
    """創建新的對話會話"""
    try:
        chat_id = chatbot.create_conversation()
        return jsonify({
            "status": "success",
            "chat_id": chat_id
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500


@app.route('/api/conversations/<chat_id>/history', methods=['GET'])
def get_conversation_history(chat_id):
    """獲取對話歷史"""
    try:
        history = chatbot.get_conversation_history(chat_id)
        return jsonify({
            "status": "success",
            "chat_id": chat_id,
            "messages": history
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500


@app.route('/api/conversations/<chat_id>/clear', methods=['POST'])
def clear_conversation(chat_id):
    """清除對話歷史（保留對話會話）"""
    try:
        success = chatbot.clear_conversation(chat_id)
        if success:
            return jsonify({
                "status": "success",
                "message": "對話歷史已清除"
            })
        else:
            return jsonify({
                "status": "error",
                "message": "對話不存在"
            }), 404
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500


@app.route('/api/conversations/<chat_id>', methods=['DELETE'])
def delete_conversation(chat_id):
    """刪除整個對話會話"""
    try:
        success = chatbot.delete_conversation(chat_id)
        if success:
            return jsonify({
                "status": "success",
                "message": "對話已刪除"
            })
        else:
            return jsonify({
                "status": "error",
                "message": "對話不存在"
            }), 404
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500


@app.route('/api/conversations', methods=['GET'])
def list_conversations():
    """列出所有對話會話"""
    try:
        conversations = chatbot.list_conversations()
        return jsonify({
            "status": "success",
            "conversations": conversations
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500


if __name__ == '__main__':
    print("=" * 60)
    print("🚀 MaiAgent API 伺服器啟動中...")
    print("=" * 60)
    print(f"📚 模式: {'多知識庫' if USE_MULTIPLE_KB else '單一知識庫'}")
    print(f"🗄️  資料庫: {'✅ 已連線' if DB_AVAILABLE else '❌ 未連線（無日誌記錄）'}")
    print("=" * 60)
    print("API 端點:")
    print("  GET  /api/health         - 健康檢查")
    print("  POST /api/query          - 非串流查詢")
    print("  POST /api/query/stream   - 串流查詢 (SSE)")
    print("  GET  /api/usage/remaining - 查詢剩餘使用次數")
    print("  GET  /api/search-history  - 查詢搜索歷史")
    print("  GET  /api/files          - 列出檔案")
    print("  GET  /api/config         - 取得配置")
    print("=" * 60)
    print("伺服器地址: http://localhost:5000")
    print("=" * 60)
    
    # 啟動伺服器
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True
    )
