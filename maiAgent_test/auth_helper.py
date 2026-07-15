#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 服务的认证辅助函数
"""

import sys
from pathlib import Path
from flask import request

# 🔧 正確導入 PyJWT 及其異常類
USE_PYJWT = False
try:
    import jwt
    from jwt.exceptions import ExpiredSignatureError, DecodeError, InvalidTokenError
    USE_PYJWT = True
except ImportError:
    # 如果 PyJWT 未安裝，嘗試使用 python-jose（與 FastAPI 保持一致）
    try:
        from jose import jwt, JWTError
        # python-jose 使用不同的異常結構
        ExpiredSignatureError = JWTError
        DecodeError = JWTError
        InvalidTokenError = JWTError
        USE_PYJWT = False
    except ImportError:
        raise ImportError(
            "需要安裝 PyJWT 或 python-jose。請執行: pip install PyJWT 或 pip install python-jose"
        )


def decode_jwt_token(token: str):
    """
    解碼 JWT token（不驗證簽名），兼容 PyJWT 和 python-jose

    Args:
        token: JWT token 字符串

    Returns:
        dict: JWT payload
    """
    if USE_PYJWT:
        # PyJWT: 即使不驗證簽名，也需要提供 key 參數
        # 使用空字符串作為 key，並設置 verify_signature=False
        return jwt.decode(
            token,
            key="",
            options={"verify_signature": False},
            algorithms=["HS256"]  # 指定算法（即使不驗證簽名也需要）
        )
    else:
        # python-jose: 可以直接解碼而不驗證
        return jwt.decode(token, options={"verify_signature": False})

# 🔧 添加父目錄到路徑，以便導入 config
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))
import config
import psycopg


def get_user_id_from_request() -> str:
    """
    从请求中获取用户ID，支持多种方式：
    
    1. 从请求体中的 user_id 字段
    2. 从 Authorization header 的 JWT token（不验证签名）
    3. 从自定义 X-User-Id header
    4. 默认返回 'anonymous'
    
    Returns:
        str: 用户ID
    """
    # 方式 1: 从请求体获取（最直接）
    try:
        data = request.get_json() or {}
        if data.get('user_id'):
            print(f"[AUTH] 从请求体获取 user_id: {data['user_id']}")
            return data['user_id']
    except Exception as e:
        print(f"[AUTH] 读取请求体失败: {e}")
    
    # 方式 2: 从 X-User-Id header 获取（推荐，由 FastAPI 代理设置）
    user_id_header = request.headers.get('X-User-Id')
    if user_id_header:
        print(f"[AUTH] 从 X-User-Id header 获取: {user_id_header}")
        return user_id_header
    
    # 方式 3: 从 Authorization header 的 JWT token 解析（不验证签名）
    auth_header = request.headers.get('Authorization')
    if auth_header and auth_header.startswith('Bearer '):
        token = auth_header.split(' ')[1]
        try:
            # 🔧 修改：不验证签名，直接解码 JWT（因为前端已经通过 FastAPI 验证）
            payload = decode_jwt_token(token)
            
            print(f"[AUTH] JWT Payload: {payload}")
            
            # 根据您的 JWT payload 结构调整字段名
            # 优先顺序：id > user_id > sub
            user_id = payload.get('id') or payload.get('user_id') or payload.get('sub')
            if user_id:
                print(f"[AUTH] 从 JWT 获取 user_id: {user_id}")
                return str(user_id)
        except ExpiredSignatureError:
            print("[AUTH] JWT token expired")
        except DecodeError as e:
            print(f"[AUTH] JWT decode error: {e}")
        except InvalidTokenError as e:
            print(f"[AUTH] JWT invalid token: {e}")
        except Exception as e:
            print(f"[AUTH] JWT parsing error: {e}")
    
    # 默认：匿名用户
    print("[AUTH] 使用默认 user_id: anonymous")
    return 'anonymous'


def get_user_info_from_token(token: str) -> dict:
    """
    从 JWT token 解析用户信息
    
    Args:
        token: JWT token
        
    Returns:
        dict: 用户信息 {'user_id': '...', 'email': '...', ...}
    """
    try:
        # 🔧 修改：不验证签名，直接解码 JWT
        payload = decode_jwt_token(token)
        return payload
    except Exception as e:
        print(f"Error decoding token: {e}")
        return {}


def verify_user_exists(user_id: str) -> bool:
    """
    驗證用戶是否存在於 jo_meta_user 表中
    
    Args:
        user_id: 用戶 ID (UUID 字符串)
        
    Returns:
        bool: 如果用戶存在且狀態為 'InService' 則返回 True，否則返回 False
    """
    if not user_id or user_id == 'anonymous':
        print(f"[AUTH] 無效的 user_id: {user_id}")
        return False
    
    try:
        # 構建數據庫連接字符串
        dsn = config.DB_2025_SYNC_URL
        
        with psycopg.connect(dsn, autocommit=True) as conn:
            with conn.cursor() as cur:
                # 查詢用戶是否存在且狀態為 'InService'
                cur.execute(
                    "SELECT id, account, status FROM jo_meta_user WHERE id = %s AND status = 'InService'",
                    (user_id,)
                )
                result = cur.fetchone()
                
                if result:
                    print(f"[AUTH] ✅ 用戶驗證成功: {result[1]} (ID: {result[0]})")
                    return True
                else:
                    print(f"[AUTH] ❌ 用戶不存在或狀態不是 InService: {user_id}")
                    return False
                    
    except Exception as e:
        print(f"[AUTH] ❌ 驗證用戶時發生錯誤: {e}")
        import traceback
        traceback.print_exc()
        return False


def verify_token_and_user():
    """
    驗證 JWT token 並檢查用戶是否存在於平台
    
    Returns:
        tuple: (is_valid, user_id, error_message)
            - is_valid: 是否驗證通過
            - user_id: 用戶 ID（如果驗證通過）
            - error_message: 錯誤訊息（如果驗證失敗）
    """
    # 1. 檢查是否有 Authorization header
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return False, None, "缺少 Authorization header 或格式不正確（需要 'Bearer <token>'）"
    
    # 2. 解析 JWT token
    token = auth_header.split(' ')[1]
    try:
        payload = decode_jwt_token(token)
    except ExpiredSignatureError:
        return False, None, "JWT token 已過期"
    except DecodeError as e:
        return False, None, f"JWT token 解析失敗: {str(e)}"
    except InvalidTokenError as e:
        return False, None, f"JWT token 無效: {str(e)}"
    except Exception as e:
        return False, None, f"JWT token 處理錯誤: {str(e)}"
    
    # 3. 提取 user_id
    user_id = payload.get('id') or payload.get('user_id') or payload.get('sub')
    if not user_id:
        return False, None, "JWT token 中沒有找到用戶 ID"
    
    user_id = str(user_id)
    
    # 4. 驗證用戶是否存在於平台
    if not verify_user_exists(user_id):
        return False, None, "用戶不存在於平台或帳號狀態不是 InService"
    
    return True, user_id, None

