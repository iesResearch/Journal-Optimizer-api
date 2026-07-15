from fastapi import Request, Response
from sqlalchemy.ext.asyncio import AsyncSession
from models.year_2024.jo_log import JOMetaLogModel
from db import get_async_db
from functools import wraps
import time
import logging
import uuid
from schemas.user import UserToken, UserSchema

def log_api_call_decorator():
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            print("Entering wrapper function")
            request = kwargs.get('request') or next((arg for arg in args if isinstance(arg, Request)), None)
            current_user = kwargs.get('current_user')
            if current_user is None:
                print("No current_user found in kwargs")
            else:
                print(f"Current user: {current_user}")

            if not request:
                print(f"Request object not found for function: {func.__name__}")
                logging.warning(f"Request object not found for function: {func.__name__}")
                return await func(*args, **kwargs)

            print(f"Wrapper called for function: {func.__name__}")
            logging.info(f"Wrapper called for function: {func.__name__}")
            
            start_time = time.time()
            
            try:
                print("Calling the wrapped function")
                response = await func(*args, **kwargs)
                print("Wrapped function call completed")
            except Exception as e:
                print(f"Error in API call: {str(e)}")
                logging.error(f"Error in API call: {str(e)}")
                raise
            
            process_time = time.time() - start_time
            
            try:
                print("Attempting to log API call")
                async for db in get_async_db():
                    async with db.begin():
                        print("Async database session created")
                        logging.info("Async database session created")
                        
                        status_code = 200 if isinstance(response, dict) else getattr(response, 'status_code', None)
                        
                        # 獲取 user_id
                        user_id = None
                        if func.__name__ == 'login' and isinstance(response, UserToken):
                            user_id = response.user.id if response.user else None
                            print(f"User ID from login: {user_id}")
                        else:
                            # 檢查是否有 current_user 參數
                            current_user = kwargs.get('current_user')
                            if current_user:
                                if hasattr(current_user, 'id'):
                                    user_id = current_user.id
                                    print(f"User ID from current_user: {user_id}")
                                else:
                                    print(f"current_user object does not have 'id' attribute: {current_user}")
                            else:
                                print("No current_user found in kwargs")
                        
                        # 獲取 URL 路徑參數
                        path_params = request.path_params
                        keywords = path_params.get("param")  # 假設參數名為 "param"

                        log_entry = JOMetaLogModel(
                            endpoint=str(request.url.path),
                            method=request.method,
                            status_code=status_code,
                            response_time=process_time,
                            user_agent=request.headers.get("user-agent"),
                            ip_address=request.client.host,
                            query_params=dict(request.query_params),
                            issn=request.path_params.get("issn"),
                            keywords=keywords,
                            user_id=user_id,
                        )
                        
                        db.add(log_entry)
                        await db.commit()
                        print(f"Log entry added to database: {log_entry}")
                        logging.info(f"Log entry added to database: {log_entry}")
                    print("Database session closed")
            except Exception as e:
                print(f"Error adding log entry to database: {str(e)}")
                logging.error(f"Error adding log entry to database: {str(e)}")
            
            print("Exiting wrapper function")
            return response
        return wrapper
    return decorator