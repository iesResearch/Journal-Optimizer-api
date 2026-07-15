from sqlalchemy import Column, String, Integer,Float,Boolean
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class JOMetaIsOpenAccessModel(Base):
    __tablename__ = 'jo_meta_is_open_access'
    id = Column(String, primary_key=True)
    issn = Column(String)
    is_open_access = Column(Boolean)