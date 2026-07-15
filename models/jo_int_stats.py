from sqlalchemy import Column, String, Integer,Numeric
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class JOMetaInternationalStatsModel(Base):
    __tablename__ = 'jo_meta_international_stats'
    id = Column(Integer, primary_key=True, autoincrement=True)
    issn = Column(String, primary_key=True)
    affiliations_country = Column(String)
    country_count = Column(Integer)
    country_percentage = Column(Numeric(10,2))
