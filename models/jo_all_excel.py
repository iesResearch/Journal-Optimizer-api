from sqlalchemy import Column, String, Integer,Float,Boolean,ARRAY
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class JOAllExcelDataModel(Base):
    __tablename__ = 'jo_meta_all_excel_data'
    id = Column(Integer, primary_key=True, autoincrement=True)
    jo_rank = Column(String)
    title = Column(String)
    jo_type = Column(String)  
    issn = Column(String)
    issn2 = Column(String)
    fix_issn = Column(String)
    sjr = Column(String)
    sjr_best_quartile = Column(String)
    country = Column(String)
    region = Column(String)
    publisher = Column(String)
    coverage = Column(String)
    categories = Column(String)
    areas = Column(String)
    # doaj_fee = Column(String)
    # usd_fee = Column(String)
    is_open_access = Column(Boolean)
    # 2024年指标
    citation_count_mean = Column(Float)
    sum_article = Column(Integer)
    sum_cited = Column(Integer)
    languages = Column(ARRAY(String), nullable=False)


