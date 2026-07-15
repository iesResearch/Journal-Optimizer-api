from typing import Optional
from pydantic import BaseModel, EmailStr,Field, validator,UUID4,IPvAnyAddress
from datetime import datetime
from enum import Enum
import re

class UserBase(BaseModel):
    account: str
    name: str
    email: Optional[EmailStr] = None
    country: str
    permission: str
    description: Optional[str] = None

class UserCreate(UserBase):
    password: str

class UserUpdate(UserBase):
    password: Optional[str] = None

# class UserSchema(UserBase):
#     id: UUID4
#     created_at: datetime
#     status: str

#     class Config:
#         from_attributes = True
#         exclude_unset = True

class UserLogin(UserBase):
    access_token: str


class TokenData(BaseModel):
    username: Optional[str] = None
    permission: Optional[str] = None

class ForNotificationUser(BaseModel):
    id: UUID4
    name: str

# 保留原有的簡單類
class User(BaseModel):
    account: str

class UserIn(User):
    password: str

# 保留原有的 schema
class TokenDataSchema(BaseModel):
    username: Optional[str] = None
    permission: Optional[str] = None

class Permission(str, Enum):
    ADMIN = "admin"
    USER = "user"
    GUEST = "guest"

class UserBaseSchema(BaseModel):
    account: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    email: Optional[EmailStr] = None
    country: str = Field(..., min_length=1)
    permission: Permission = Field(..., description="User permission level")
    description: Optional[str] = None

    @validator('account')
    def validate_account(cls, v):
        if not v.strip():
            raise ValueError("Account cannot be empty or whitespace")
        return v.strip()

class UserSchema(UserBaseSchema):
    id: UUID4
    created_at: datetime
    status: str

    class Config:
        from_attributes = True
        exclude_unset = True

class ForNotificationUserBaseSchema(BaseModel):
    id: UUID4
    name: str

class UserLoginSchema(UserBaseSchema):
    access_token: str

class UserCreateSchema(UserBaseSchema):
    password: str = Field(..., min_length=8)

    @validator('password')
    def validate_password(cls, v):
        if not v.strip():
            raise ValueError("Password cannot be empty or whitespace")
        return v

class UserUpdateSchema(UserBaseSchema):
    password: Optional[str] = None

class TokenSchema(BaseModel):
    access_token: str
    # refresh_token: str
    token_type: str

class UserToken(TokenSchema):
    user: UserSchema

class ContactToken(TokenSchema):
    pass

class IPAllowlistCreate(BaseModel):
    start_ip: IPvAnyAddress
    end_ip: Optional[IPvAnyAddress] = None
    description: Optional[str] = None