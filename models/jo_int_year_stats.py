from sqlalchemy import Column, String, Integer,Numeric
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class JOMetaInternationalYearStatsModel(Base):
    __tablename__ = 'jo_meta_international_year_stats'
    id = Column(Integer, primary_key=True, autoincrement=True)
    issn = Column(String)
    year = Column(String)
    count = Column(Integer)
