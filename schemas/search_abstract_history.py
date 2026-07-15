from typing import Optional,List
from pydantic import BaseModel, EmailStr,Field, validator,UUID4,IPvAnyAddress
from datetime import datetime
from enum import Enum
import re
from uuid import UUID


class SearchHistoryItem(BaseModel):
    id: UUID
    user_id: UUID
    query: str
    timestamp: datetime
    result_count: Optional[int] = None
    search_params: Optional[dict] = None
    ip_address: Optional[str] = None

    class Config:
        from_attributes = True

class PaginatedSearchHistory(BaseModel):
    items: List[SearchHistoryItem]
    total: int
    page: int
    page_size: int
    total_pages: int