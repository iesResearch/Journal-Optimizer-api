from typing import Optional, List, Dict, Union, Any
from pydantic import BaseModel, Field, validator
from enum import Enum


class SortOrder(str, Enum):
    asc = "asc"
    desc = "desc"

class SortBy(str, Enum):
    title = "title"
    issn = "issn"

class FeeCurrency(str, Enum):
    USD = "USD"
    EUR = "EUR"
    GBP = "GBP"

class ListPostRequest(BaseModel):
    num: int = Field(10, ge=1, le=100, description="Number of posts per page")
    page: int = Field(1, ge=1, description="Page number")
    sort: SortOrder = Field(default=SortOrder.asc, description="Sort order")
    op: SortBy = Field(default=SortBy.issn, description="Sort by")

    class Config:
        extra = "ignore"  # This will ignore any extra fields in the input

class FilterInSchema(BaseModel):
    SJR: Optional[str] = Field(default="", description="SJR description")
    category: Optional[str] = Field(default="", description="Category description")
    openAccess: Optional[str] = Field(default="", description="Open access description")
    publisher: Optional[str] = Field(default="", description="Publisher description")
    languages: Optional[str] = Field(default="", description="Languages filter, separated by |")
    feeMin: Optional[float] = Field(default=None, description="Minimum fee")
    feeMax: Optional[float] = Field(default=None, description="Maximum fee")
    feeCurrency: Optional[FeeCurrency] = Field(default=None, description="Fee currency")
    issns: Optional[List[str]] = Field(default=None, description="List of specific ISSNs to filter")

    class Config:
        extra = "ignore"  # This will ignore any extra fields in the input


class WarningModel(BaseModel):
    field_or_type: Optional[str] = None
    issn: Optional[str] = None
    journal_title: Optional[str] = None
    by_source: Optional[str] = None
    jcr_title: Optional[str] = None
    id: Optional[int] = None
    release_year: Optional[str] = None
    warning_level: Optional[str] = None

class JournalMetaModel(BaseModel):
    Title: str
    Issn: str
    SJR_Best_Quartile: str
    Categories: str
    Publisher: str
    sum_article: int
    sum_cited: int
    warning: Optional[List[WarningModel]] = None

class JournalFeeModel(BaseModel):
    EUR: Optional[float] = None
    GBP: Optional[float] = None
    USD: Optional[float] = None
    license: str = ""
    apc: Optional[Union[float, str]] = None

class OpenAccessColor(str, Enum):
    green = "green"
    bronze = "bronze"
    gold = "gold"
    unknown = "Unknown"
    hybrid = "hybrid"

class JournalOpenAccessModel(BaseModel):
    issn: str
    colour: Optional[OpenAccessColor] = None
    count: int

class YearCountModel(BaseModel):
    year: int
    count: int

class FieldOfStudyModel(BaseModel):
    topic: str
    count: int
    percentage: float

class ExtraInfoModel(BaseModel):
    romeo_link: Optional[str] = None
    homepage: Optional[str] = None
    doaj_link: Optional[str] = None
    sjr_link: Optional[str] = None
    embed_sjr: Optional[str] = None
    sinta_link: Optional[str] = None
    j_stage_link: Optional[str] = None
    sjr_homepages: Optional[str] = None
    sjr_how_to_publish_in_this_journal: Optional[str] = None
    dergipark_link: Optional[str] = None
    trdizin_link: Optional[str] = None
    email: Optional[str] = None
    kci_link: Optional[str] = None
    scielo_link: Optional[str] = None

class TitleInfo(BaseModel):
    title: str
    lens_id: Optional[str] = None
    fields_of_study: List[str]
    source: Optional[str] = None  # 'articles' or 'eurekalert'
    doi: Optional[str] = None
    pr_id: Optional[str] = None
    year: Optional[int] = None

    class Config:
        from_attributes = True

    @validator('fields_of_study')
    def sort_fields_of_study(cls, v):
        return sorted(v) if v else []

class JournalDetailResponse(BaseModel):
    CitationMean: Optional[float]
    article_source_country_list: List[Dict[str, Optional[Union[str, int]]]]
    extraInfo: Dict[str, Optional[str]]
    FieldOfStudy: List[Dict[str, Union[str, int, float]]]
    HasMoreCountries: bool
    HasMoreFieldOfStudy: bool
    InternationalCollaborationRatio: Optional[float]
    JournalFee: Dict[str, Optional[Union[float, str]]]
    JournalFee_DOAJ: Optional[float]
    JournalInternationalCollaborationYear: List[Dict[str, int]]
    JournalMeta: Dict[str, Any]
    JournalOpenAccess: List[Dict[str, Any]]
    openaccess: Optional[bool]
    PublicationYear: List[Dict[str, int]]
    sumOfStudyField: int
    sumPublicationYear: int
    TimesCited: Optional[int]
    additional_titles: List[TitleInfo]
    total_additional_titles: Optional[int] = None
    articles_titles_count: Optional[int] = None
    eurekalert_titles_count: Optional[int] = None
    eurekalert_in_displayed: Optional[int] = None  # 🔧 新增：当前显示文章中的 EurekAlert 数量
    references_count: Optional[int]
    # 🔧 新增：文章分页相关字段
    has_more_articles: Optional[bool] = None
    articles_displayed: Optional[int] = None
    articles_limit: Optional[int] = None

    class Config:
        from_attributes = True


class PublisherFilterResponse(BaseModel):
    """筛选器响应 - 返回所有可用的筛选选项"""
    SJR: List[str]
    category: List[Dict[str, Union[str, int]]]
    publisher: List[Dict[str, Union[str, int]]]
    languages: List[Dict[str, Union[str, int]]]

    class Config:
        from_attributes = True


class JournalRecord(BaseModel):
    """期刊记录"""
    Title: str
    Issn1: str
    SJR_Best_Quartile: Optional[str]
    Categories: Optional[str]
    Publisher: Optional[str]
    openaccess: Optional[bool]
    InternationalCollaboration: Optional[float]
    sum_article: Optional[int]
    sum_cited: Optional[int]
    CitationMean: Optional[float]
    FieldOfStudy: List[Dict[str, Union[str, int, float]]]
    warning: Optional[Any]
    languages: Optional[List[str]]
    APC: Dict[str, Optional[float]]
    references_count: int
    data_source: Optional[str] = None
    eurekalert_titles_count: int = 0

    class Config:
        from_attributes = True


class JournalListResponse(BaseModel):
    """期刊列表响应"""
    record: List[JournalRecord]
    categories: List[Dict[str, Union[str, int]]]
    publishers: List[Dict[str, Union[str, int]]]
    totalNumber: int
    totalNumber2: int

    class Config:
        from_attributes = True


class JournalListCombinedResponse(BaseModel):
    """合并期刊列表响应（包含常规期刊和缺失期刊）"""
    record: List[JournalRecord]
    categories: List[Dict[str, Union[str, int]]]
    publishers: List[Dict[str, Union[str, int]]]
    totalNumber: int
    totalNumber2: int
    regular_journals_count: int
    missing_journals_count: int
    api_type: str

    class Config:
        from_attributes = True


class InternationalCollaborationResponse(BaseModel):
    """国际合作响应"""
    JournalInternationalCollaboration: List[Dict[str, Union[str, int, float]]]
    TotalPapers: int
    InternationalPapers: int
    InternationalCollaborationRatio: float

    class Config:
        from_attributes = True


class CountryCountsResponse(BaseModel):
    """作者国家统计响应"""
    total: int
    countries: List[Dict[str, Union[str, int, float]]]

    class Config:
        from_attributes = True


class DebugIssnResponse(BaseModel):
    """调试 ISSN 响应"""
    input_issns: List[str]
    cleaned_issns: List[str]
    regular_journals: List[Dict[str, Optional[str]]]
    missing_journals: List[Dict[str, Optional[str]]]
    regular_count: int
    missing_count: int

    class Config:
        from_attributes = True
