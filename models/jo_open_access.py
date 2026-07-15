from sqlalchemy import Column, String, JSON
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class JOMetaOpenAccessModel(Base):
    __tablename__ = 'jo_meta_open_access'

    issn = Column(String, primary_key=True)
    lens_id = Column(String, primary_key=True)
    open_access = Column(JSON)