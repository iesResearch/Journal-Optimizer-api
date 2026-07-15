from sqlalchemy import Column, String, Integer,Float
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class JOMetaPublishedYearModel(Base):
    __tablename__ = 'jo_meta_published_year'
    id = Column(Integer, primary_key=True, autoincrement=True)
    issn = Column(String, primary_key=True)
    year_published = Column(String)
    publication_count = Column(Integer)
