from sqlalchemy import Column, String, Integer,Float
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class JOMetaCitationsCountModel(Base):
    __tablename__ = 'jo_meta_citations_count'

    issn = Column(String, primary_key=True)
    total_scholarly_citations_count = Column(Integer)
    count_issn = Column(Integer)
    average_scholarly_citations_count = Column(Float)
