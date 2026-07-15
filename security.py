import datetime
from fastapi import status, HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer,OAuth2AuthorizationCodeBearer
from models.year_2024.jo_user import JOMetaUserModel
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession
from db import get_async_db
from sqlalchemy import select
from schemas.user import TokenDataSchema
import config
from datetime import datetime, timedelta
import time
import uuid
import secrets
from fastapi import Request,Response
from models.year_2024.jo_user import JOUserIPAllowlist
from ipaddress import ip_address
from uuid import UUID
from typing import Optional
import config
import hashlib
import logging
import os

logger = logging.getLogger(__name__)

SECRET_KEY = os.environ.get("JWT_SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY is required")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 180
ACCESS_TOKEN_EXPIRE_DAYS = 30
FRESH_TOKEN_EXPIRE_MINUTES = ACCESS_TOKEN_EXPIRE_DAYS * 24 * 60

is_production = config.ENVIRONMENT == 'production'
if is_production:
    oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/2025_api_jo/login")
else:
    oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")

optional_oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/2025_api_jo/login", auto_error=False)

# 配置密碼上下文，使用 bcrypt 並設置錯誤處理
try:
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
except Exception as e:
    logger.warning(f"Failed to initialize bcrypt context: {e}, trying alternative configuration")
    pwd_context = CryptContext(schemes=["bcrypt"])

# 用於存儲已登出的 token
token_blacklist = set()


def truncate_password_to_72_bytes(password: str) -> str:
    """
    將密碼截斷至 72 bytes (bcrypt 限制)
    
    Args:
        password: 原始密碼
        
    Returns:
        str: 截斷後的密碼
    """
    if not isinstance(password, str):
        password = str(password)
    
    password_bytes = password.encode('utf-8')
    if len(password_bytes) <= 72:
        return password
    
    # 截斷到 72 bytes,並確保不會破壞 UTF-8 字符
    truncated = password_bytes[:72]
    # 嘗試解碼,如果失敗則繼續縮短直到成功
    for i in range(72, 68, -1):
        try:
            return truncated[:i].decode('utf-8')
        except UnicodeDecodeError:
            continue
    
    # 如果都失敗,使用 ignore 錯誤
    return truncated[:72].decode('utf-8', errors='ignore')


def get_password_hash(password: str) -> str:
    """
    生成密碼哈希
    
    Args:
        password: 原始密碼
        
    Returns:
        str: 哈希後的密碼
    """
    try:
        # 確保密碼不超過 72 bytes
        password = truncate_password_to_72_bytes(password)
        return pwd_context.hash(password)
    except Exception as e:
        logger.error(f"Password hashing error: {str(e)}")
        raise


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    驗證密碼
    
    Args:
        plain_password: 原始密碼
        hashed_password: 哈希後的密碼
        
    Returns:
        bool: 是否匹配
    """
    try:
        # 確保密碼不超過 72 bytes
        plain_password = truncate_password_to_72_bytes(plain_password)
        
        # 確保 hashed_password 是字符串
        if not isinstance(hashed_password, str):
            hashed_password = str(hashed_password)
        
        return pwd_context.verify(plain_password, hashed_password)
        
    except ValueError as e:
        error_msg = str(e)
        if "cannot be longer than 72 bytes" in error_msg or "password" in error_msg.lower():
            logger.error(f"Password length error despite truncation: {error_msg}")
        else:
            logger.error(f"Password verification ValueError: {error_msg}")
        return False
        
    except Exception as e:
        logger.error(f"Password verification error: {type(e).__name__}: {str(e)}")
        return False


def create_access_token(id_: uuid.UUID, account: str, permission: str, country: str, request: Request):
    jti = secrets.token_hex(16)
    device_fingerprint = generate_device_fingerprint(request)
    jwt_data = {
        "sub": account,
        "id": str(id_),
        "permission": permission,
        "country": country,
        "exp": datetime.utcnow() + timedelta(minutes=60),
        "jti": jti,
        "ip": request.client.host,
        "fingerprint": device_fingerprint
    }
    encoded_jwt = jwt.encode(jwt_data, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt, jti


def generate_device_fingerprint(request):
    user_agent = request.headers.get("User-Agent", "")
    ip = request.client.host
    fingerprint_data = f"{user_agent}|{ip}"
    return hashlib.sha256(fingerprint_data.encode()).hexdigest()


def create_refresh_token(id_: uuid.UUID, account: str, permission: str, country: str, request: Request):
    device_fingerprint = generate_device_fingerprint(request)
    jwt_data = {
        "sub": account,
        "id": str(id_),
        "permission": permission,
        "country": country,
        "exp": datetime.utcnow() + timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS),
        "fingerprint": device_fingerprint
    }
    encoded_jwt = jwt.encode(jwt_data, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


async def get_user(account: str, db_session):
    print(f"Attempting to get user with account: {account}")
    try:
        start_time = time.time()
        query = select(JOMetaUserModel).filter(JOMetaUserModel.account == account)
        print(f"Executing query: {query}")
        result = await db_session.execute(query)
        user = result.scalar_one_or_none()
        end_time = time.time()
        elapsed_time = end_time - start_time
        print(f"get_user 花費時間：{elapsed_time} 秒")
        print(f"User found: {user}")
        return user
    except Exception as e:
        print(f"Error in get_user: {str(e)}")
        raise


async def authenticate_user(account: str, password: str, db_session):
    print(account)
    user = await get_user(account, db_session)
    print(user)
    if not user:
        return False
    if not verify_password(password, user.password):
        return False
    return user


async def get_optional_current_user(
    token: Optional[str] = Depends(optional_oauth2_scheme),
    request: Request = None,
    db_session: AsyncSession = Depends(get_async_db)
):
    print('token = ', token)
    if not token:
        return None
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        print(f"Decoded payload: {payload}")
        username: str = payload.get("sub")
        user_id: str = payload.get("id")
        permission: str = payload.get("permission")
        jti: str = payload.get("jti")
        ip: str = payload.get("ip")

        if username is None or jti in token_blacklist:
            return None
        if ip != request.client.host:
            return None

        user = await get_user(account=username, db_session=db_session)
        if user is None or isinstance(user, str):
            return None
        user.id = user_id
        return user
    except JWTError:
        return None
    except Exception as e:
        print(f"Error in get_optional_current_user: {str(e)}")
        return None


def get_user_id_from_token(token: str) -> str:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload.get("id")
    except JWTError:
        return None


async def get_current_user(
    response: Response,
    token: str = Depends(oauth2_scheme), 
    request: Request = None, 
    db_session: AsyncSession = Depends(get_async_db)
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        logger.info(f"Received token: {token}")
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        logger.info(f"Decoded payload: {payload}")
        
        username: str = payload.get("sub")
        user_id: str = payload.get("id")
        permission: str = payload.get("permission")
        jti: str = payload.get("jti")
        ip: str = payload.get("ip")

        if username is None or jti in token_blacklist:
            logger.warning("Invalid token: username is None or token is blacklisted")
            raise credentials_exception
        if ip != request.client.host:
            logger.warning("IP mismatch: token IP does not match request IP")
            raise credentials_exception

        token_data = TokenDataSchema(username=username, permission=permission)
    except jwt.ExpiredSignatureError:
        logger.warning("Token has expired")
        refresh_token = request.cookies.get("refresh_token")
        if not refresh_token:
            logger.error("Token expired and no refresh token available")
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired and no refresh token available")
        try:
            new_access_token, new_refresh_token = await refresh_access_token(refresh_token, request, db_session)
            
            response.set_cookie(
                key="refresh_token",
                value=new_refresh_token,
                httponly=True,
                secure=True,
                samesite="strict",
                max_age=30 * 24 * 60 * 60
            )
            
            payload = jwt.decode(new_access_token, SECRET_KEY, algorithms=[ALGORITHM])
            username: str = payload.get("sub")
            permission: str = payload.get("permission")
            token_data = TokenDataSchema(username=username, permission=permission)
            
            response.headers["New-Access-Token"] = new_access_token
            
        except HTTPException:
            logger.error("Failed to refresh token")
            raise credentials_exception
    except JWTError as e:
        logger.error(f"JWT error: {str(e)}")
        raise credentials_exception

    user = await get_user(username, db_session)
    if user is None:
        logger.warning("User not found")
        raise credentials_exception
    logger.info(f"Authenticated user: {user}")
    return user


def invalidate_token(jti: str):
    token_blacklist.add(jti)


async def refresh_access_token(refresh_token: str, request: Request, db_session: AsyncSession):
    try:
        payload = jwt.decode(refresh_token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        user_id: str = payload.get("id")
        stored_fingerprint: str = payload.get("fingerprint")
        
        current_fingerprint = generate_device_fingerprint(request)
        if stored_fingerprint != current_fingerprint:
            raise HTTPException(status_code=401, detail="Invalid refresh token")

        user = await get_user(account=username, db_session=db_session)
        if user is None or str(user.id) != user_id:
            raise HTTPException(status_code=401, detail="Invalid refresh token")
        
        new_access_token, new_jti = create_access_token(id_=user.id, account=user.account, permission=user.permission, country=user.country, request=request)
        new_refresh_token = create_refresh_token(id_=user.id, account=user.account, permission=user.permission, country=user.country, request=request)
        
        return new_access_token, new_refresh_token
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")


async def is_ip_allowed(client_ip: str, user_id: UUID, db_session: AsyncSession) -> bool:
    client_ip_obj = ip_address(client_ip)
    query = select(JOUserIPAllowlist).filter(JOUserIPAllowlist.user_id == user_id)
    result = await db_session.execute(query)
    allowed_ips = result.scalars().all()

    for ip_range in allowed_ips:
        start_ip = ip_address(ip_range.start_ip)
        if ip_range.end_ip is None:
            if client_ip_obj == start_ip:
                return True
        else:
            end_ip = ip_address(ip_range.end_ip)
            if start_ip <= client_ip_obj <= end_ip:
                return True

    return False