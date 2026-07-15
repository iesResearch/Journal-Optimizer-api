from sqlalchemy import Column, String, Integer
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class JOMetaLensCountModel(Base):
    __tablename__ = 'jo_meta_lens_count'

    issn = Column(String, primary_key=True)
    lens_count = Column(Integer)