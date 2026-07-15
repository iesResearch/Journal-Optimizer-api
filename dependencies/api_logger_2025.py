from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession
from models.year_2025.jo_meta_api_logs import JOMetaApiLogsModel
from db import get_async_db_2025
from functools import wraps
import time
import logging
from typing import Optional

logger = logging.getLogger(__name__)


def log_api_call_2025():
    """2025年API日志装饰器"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # 获取 request 对象
            request = kwargs.get('request') or next(
                (arg for arg in args if isinstance(arg, Request)), None
            )
            
            if not request:
                logger.warning(f"Request object not found for function: {func.__name__}")
                return await func(*args, **kwargs)
            
            # 获取 current_user（可能为 None）
            current_user = kwargs.get('current_user')
            
            start_time = time.time()
            status_code = 200
            response_data = None
            
            try:
                # 调用原始函数
                response = await func(*args, **kwargs)
                response_data = response
                return response
                
            except Exception as e:
                status_code = 500
                logger.error(f"Error in API call {func.__name__}: {str(e)}")
                raise
                
            finally:
                # 计算响应时间
                response_time = time.time() - start_time
                
                # 异步记录日志
                try:
                    async for db in get_async_db_2025():
                        async with db.begin():
                            # 获取 user_id
                            user_id = None
                            if current_user and hasattr(current_user, 'id'):
                                user_id = current_user.id
                            
                            # 获取路径参数
                            path_params = request.path_params
                            issn = path_params.get("issn")
                            param = path_params.get("param")
                            
                            # 提取关键词（从 param 或 query_params）
                            keywords = param if param else None
                            if not keywords and request.query_params:
                                keywords = request.query_params.get("q") or request.query_params.get("keyword")
                            
                            # 创建日志记录
                            log_entry = JOMetaApiLogsModel(
                                endpoint=str(request.url.path),
                                method=request.method,
                                status_code=status_code,
                                response_time=response_time,
                                user_agent=request.headers.get("user-agent"),
                                ip_address=request.client.host if request.client else None,
                                query_params=dict(request.query_params) if request.query_params else None,
                                issn=issn,
                                keywords=keywords,
                                user_id=user_id,
                                response_data=None  # 可以选择性存储响应数据
                            )
                            
                            db.add(log_entry)
                            await db.commit()
                            logger.info(f"API log recorded: {func.__name__} - {response_time:.3f}s")
                            
                except Exception as e:
                    logger.error(f"Error recording API log: {str(e)}")
                    # 不抛出异常，避免影响主要业务逻辑
        
        return wrapper
    return decorator

