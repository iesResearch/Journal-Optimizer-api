#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MaiAgent API 伺服器 (修復版)
✅ 新增：get_chat_history_from_db 從資料庫讀取歷史
✅ 整合：在 /api/query 接口將歷史紀錄注入 Chatbot
✅ 整合：保留原有的對話記錄寫入功能 (Log to DB)

Author: AI Assistant
Date: 2024
"""

import os
import sys
from pathlib import Path
import threading
import psycopg
import logging
import json
import time
import asyncio
import math
import uuid
from flask import Flask, request, jsonify, Response, g
from flask_cors import CORS
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import AsyncAdaptedQueuePool

# 🔧 添加父目錄到路徑
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))

from knowledge_base_chatbot import KnowledgeBaseChatbot
from auth_helper import get_user_id_from_request
import config

# 配置 logger
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# ========== 資料庫與全域變數 ==========

DATABASE_URL = config.DB_2025_URL
async_engine = None
async_session_maker = None

# 1. 初始化資料庫
def init_database():
    global async_engine, async_session_maker
    try:
        async_engine = create_async_engine(
            DATABASE_URL,
            echo=False,
            pool_timeout=30,
            pool_size=20,
            max_overflow=50,
            poolclass=AsyncAdaptedQueuePool,
            pool_pre_ping=True,
            pool_recycle=3600,
        )
        async_session_maker = sessionmaker(async_engine, class_=AsyncSession, expire_on_commit=False)
        print("✅ 資料庫連線初始化成功")
        return True
    except Exception as e:
        print(f"❌ 資料庫連線初始化失敗: {e}")
        return False

DB_AVAILABLE = init_database()

# 2. 配置 Chatbot
API_KEY = os.environ.get("MAIAGENT_API_KEY", "")
CHATBOT_ID = os.environ.get("MAIAGENT_CHATBOT_ID", "")
KNOWLEDGE_BASE_ID = os.environ.get("MAIAGENT_KB_ID", "")
USE_MULTIPLE_KB = False # 根據您的設定調整

SYSTEM_PROMPT = """You are a professional document assistant.
1. Use knowledge base documents to answer questions.
2. Respond in the SAME LANGUAGE as the user's question.
"""

if USE_MULTIPLE_KB:
    knowledge_bases = [{"knowledgeBaseId": "KB_ID", "chatbotFileIds": [], "hasUserSelectedAll": "True"}]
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
        system_prompt=SYSTEM_PROMPT
    )

# ========== 輔助函數 ==========

def get_client_ip() -> str:
    if request.headers.get('X-Forwarded-For'):
        return request.headers.get('X-Forwarded-For').split(',')[0].strip()
    if request.headers.get('X-Real-IP'):
        return request.headers.get('X-Real-IP')
    return request.remote_addr or '0.0.0.0'

# 🆕 關鍵新增：從資料庫讀取歷史對話
def get_chat_history_from_db(chat_id: str, limit: int = 5) -> list:
    """
    從 jo_meta_ai_search_history 表讀取指定 chat_id 的對話
    """
    if not chat_id or not DB_AVAILABLE:
        return []
        
    try:
        dsn = config.DB_2025_SYNC_URL
        
        # 查詢最新的 N 筆對話 (User Query & AI Response)
        # 注意：我們要按時間倒序取，然後反轉回來，以保持對話順序
        sql = """
            SELECT query, response_data 
            FROM jo_meta_ai_search_history 
            WHERE chat_id = %s 
            ORDER BY created_at DESC 
            LIMIT %s
        """
        
        history_messages = []
        
        with psycopg.connect(dsn, autocommit=True) as conn:
            with conn.cursor() as cur:
                cur.execute(sql, (chat_id, limit))
                rows = cur.fetchall()
                
                # 反轉順序：最舊的在前面
                for row in reversed(rows):
                    user_query = row[0]
                    response_data = row[1]
                    assistant_response = ""
                    
                    # 解析 response_data
                    if isinstance(response_data, dict):
                        assistant_response = response_data.get('full_response', '')
                    elif isinstance(response_data, str):
                        try:
                            rd = json.loads(response_data)
                            assistant_response = rd.get('full_response', '')
                        except:
                            pass
                            
                    if user_query and assistant_response:
                        history_messages.append({"role": "user", "content": user_query})
                        history_messages.append({"role": "assistant", "content": assistant_response})
                        
        return history_messages
        
    except Exception as e:
        logger.error(f"讀取歷史失敗: {e}")
        return []

# (此處省略 check_usage_limit, get_usage_info 等函數，請保持原檔內容)
# 為了版面整潔，假設 check_usage_limit 存在

def check_usage_limit(user_id, ip):
    # 簡化的 mock，請替換回您原本的完整邏輯
    return True, None, 0, 100 

# ========== 日誌記錄 (保持不變) ==========

async def log_to_database_async(log_data: dict, log_type: str = 'api'):
    if not DB_AVAILABLE or not async_session_maker:
        return
    async with async_session_maker() as session:
        try:
            from sqlalchemy import text
            if log_type == 'api':
                # API Log Logic...
                pass 
            else:  # search
                # 確保資料格式正確
                response_data = log_data.get('response_data')
                if isinstance(response_data, dict):
                    log_data['response_data'] = json.dumps(response_data)
                
                issn_list = log_data.get('issn_list', [])
                if isinstance(issn_list, list):
                    log_data['issn_list'] = json.dumps(issn_list)
                
                query = text("""
                    INSERT INTO jo_meta_ai_search_history 
                    (id, user_id, query, result_count, search_params, ip_address, chat_id, response_data, issn_list, created_at)
                    VALUES 
                    (:id, :user_id, :query, :result_count, :search_params, :ip_address, :chat_id, :response_data::jsonb, :issn_list::jsonb, NOW())
                """)
                await session.execute(query, log_data)
            await session.commit()
        except Exception as e:
            print(f"日誌記錄失敗: {e}")
            await session.rollback()

def run_async_task(coro):
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(coro)
        loop.close()
    except Exception as e:
        print(f"Async Task Error: {e}")

# ========== 中介軟體 ==========

@app.before_request
def before_request():
    g.start_time = time.time()
    g.client_ip = get_client_ip()
    g.user_agent = request.headers.get('User-Agent')
    g.endpoint = request.path
    g.method = request.method

# ========== API 端點 ==========

@app.route('/api/query', methods=['POST'])
def query():
    """非串流查詢 API (支援 DB 歷史讀取)"""
    try:
        data = request.get_json()
        question = data.get('question')
        if not question:
            return jsonify({"status": "error", "message": "Missing question"}), 400
            
        chat_id = data.get('chat_id')
            
        user_id = get_user_id_from_request()
        user_name = data.get('user_name')
        user_name = data.get('user_name')
        user_name = data.get('user_name')
        file_ids = data.get('file_ids')
        user_name = data.get('user_name')
        custom_prompt = data.get('custom_prompt')
        save_history = data.get('save_history', True)

        # 檢查權限
        client_ip = g.client_ip
        is_allowed, msg, usage, limit = check_usage_limit(user_id, client_ip)
        if not is_allowed:
            return jsonify({"status": "error", "message": msg}), 429

        # 🆕 1. 從 DB 讀取歷史
        history_messages = get_chat_history_from_db(chat_id, limit=5)

        # 🆕 2. 呼叫 Chatbot (傳入歷史)
        response = chatbot.query_non_stream(
            message=question,
            chat_id=chat_id,
            file_ids=file_ids,
            custom_prompt=custom_prompt,
            save_history=save_history,
            history_messages=history_messages,
            user_id=user_id,
            user_name=user_name,
            client_ip=g.client_ip
        )
        chat_id = response.get('chat_id') or chat_id
        
        # 3. 記錄到 DB (如果成功)
        if response.get('status') == 'success' and DB_AVAILABLE and save_history and chat_id:
            search_record = {
                'id': str(uuid.uuid4()),
                'user_id': user_id,
                'query': question,
                'result_count': len(response.get('issn_list', [])),
                'search_params': json.dumps({'size': len(response.get('issn_list', [])), 'type': 'ai_query'}),
                'ip_address': g.client_ip,
                'chat_id': chat_id,
                'issn_list': response.get('issn_list', []),
                'response_data': {'full_response': response.get('content', '')}
            }
            threading.Thread(target=run_async_task, args=(log_to_database_async(search_record, 'search'),), daemon=True).start()
        
        return jsonify(response)
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/query/stream', methods=['POST'])
def query_stream():
    """串流查詢 API (支援 DB 歷史讀取)"""
    try:
        data = request.get_json()
        question = data.get('question')
        if not question:
            return jsonify({"status": "error", "message": "Missing question"}), 400
            
        chat_id = data.get('chat_id')
            
        user_id = get_user_id_from_request()
        file_ids = data.get('file_ids')
        custom_prompt = data.get('custom_prompt')
        save_history = data.get('save_history', True)
        user_name = data.get('user_name')

        client_ip = g.client_ip
        is_allowed, msg, usage, limit = check_usage_limit(user_id, client_ip)
        if not is_allowed:
            # 返回錯誤事件流
            error_payload = {
                "status": "error",
                "content": msg,
                "error": True,
                "done": True
            }
            return Response(
                json.dumps(error_payload, ensure_ascii=False) + "\n",
                mimetype='text/plain',
                headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'},
                status=429
            )

        # 🆕 1. 從 DB 讀取歷史
        history_messages = get_chat_history_from_db(chat_id, limit=5)

        def generate():
            # 發送用量資訊
            yield json.dumps({'type': 'usage_info', 'limit': limit, 'current': usage}, ensure_ascii=False) + "\n"
            
            final_response = None
            conversation_id = chat_id
            
            # 🆕 2. 呼叫 Chatbot Stream (傳入歷史)
            for chunk in chatbot.query_stream(
                message=question,
                chat_id=chat_id,
                file_ids=file_ids,
                custom_prompt=custom_prompt,
                save_history=save_history,
                history_messages=history_messages,
                user_id=user_id,
                user_name=user_name,
                client_ip=client_ip
            ):
                if chunk.get('done'):
                    final_response = chunk
                if chunk.get('chat_id'):
                    conversation_id = chunk.get('chat_id') or conversation_id
                yield json.dumps(chunk, ensure_ascii=False) + "\n"

            # 3. 串流結束後記錄到 DB
            if final_response and final_response.get('status') == 'success' and DB_AVAILABLE and save_history and conversation_id:
                search_record = {
                    'id': str(uuid.uuid4()),
                    'user_id': user_id,
                    'query': question,
                    'result_count': len(final_response.get('issn_list', [])),
                    'search_params': json.dumps({'type': 'ai_stream'}),
                    'ip_address': client_ip,
                    'chat_id': conversation_id,
                    'issn_list': final_response.get('issn_list', []),
                    'response_data': {'full_response': final_response.get('full_response', '')}
                }
                # 使用新的線程寫入 DB，避免阻塞
                threading.Thread(target=run_async_task, args=(log_to_database_async(search_record, 'search'),), daemon=True).start()

        return Response(generate(), mimetype='text/plain', headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# ========== 其他路由 (歷史記錄查詢等) ==========

@app.route('/api/search-history', methods=['GET'])
def get_search_history():
    """查詢歷史記錄 (保持原樣)"""
    # 您的原代碼實作...
    return jsonify({"items": []}) 

if __name__ == '__main__':
    print("🚀 Server Starting...")
    app.run(host='0.0.0.0', port=5000, debug=True)
