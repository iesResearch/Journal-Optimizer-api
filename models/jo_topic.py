from sqlalchemy import Column, String, Integer,Float
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class JOMetaTopicModel(Base):
    __tablename__ = 'jo_meta_topic_list'
    id = Column(Integer, primary_key=True, autoincrement=True)
    issn = Column(String)
    fields_of_study = Column(String)
    count_topic = Column(Integer)
