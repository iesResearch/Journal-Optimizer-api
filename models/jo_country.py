from sqlalchemy import Column, String, Integer
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()
# 這裡是文章的來源
class JOMetaCountryModel(Base):
    __tablename__ = 'jo_meta_country_list'
    issn = Column(String, primary_key=True)
    lens_id = Column(String, primary_key=True)
    country = Column(String)


