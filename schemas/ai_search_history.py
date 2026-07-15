from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class SearchParamsSchema(BaseModel):
    """搜索参数 Schema"""
    size: int = Field(default=10, description="结果数量")
    search_type: str = Field(default="ai_query", description="搜索类型")


class AISearchHistoryItemSchema(BaseModel):
    """单条搜索历史记录 Schema"""
    id: str = Field(description="记录ID")
    user_id: str = Field(description="用户ID")
    query: str = Field(description="查询问题")
    timestamp: str = Field(description="时间戳（ISO格式）")
    result_count: int = Field(description="结果数量")
    search_params: SearchParamsSchema = Field(description="搜索参数")
    ip_address: str = Field(description="IP地址")
    
    class Config:
        from_attributes = True


class AISearchHistoryResponseSchema(BaseModel):
    """搜索历史列表响应 Schema"""
    items: List[AISearchHistoryItemSchema] = Field(description="搜索历史列表")
    total: int = Field(description="总记录数")
    page: int = Field(description="当前页码")
    page_size: int = Field(description="每页数量")
    total_pages: int = Field(description="总页数")
    
    class Config:
        from_attributes = True


class CreateSearchHistorySchema(BaseModel):
    """创建搜索历史记录 Schema"""
    user_id: str = Field(description="用户ID")
    query: str = Field(description="查询问题")
    result_count: int = Field(default=0, description="结果数量")
    search_params: Optional[SearchParamsSchema] = None
    ip_address: Optional[str] = None
    chat_id: Optional[str] = None
    response_data: Optional[dict] = None

