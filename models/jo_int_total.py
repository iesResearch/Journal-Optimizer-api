from sqlalchemy import Column, String, Integer
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class JOMetaInternationalTotalModel(Base):
    __tablename__ = 'jo_meta_international_total'
    issn = Column(String, primary_key=True)
    international_collaboration_total = Column(Integer)

