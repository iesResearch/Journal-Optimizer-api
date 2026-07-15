from sqlalchemy import Column, String, Integer,Float,Text
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class JOMetaWarniongJournalModel(Base):
    __tablename__ = 'jo_meta_warning_journal'

    id = Column(Integer, primary_key=True)
    issn = Column(String(255))
    release_year = Column(String(255))
    field_or_type = Column(String(255))
    jcr_title = Column(String(255))
    journal_title = Column(String(255),index=True)
    warning_level = Column(String(255))
    by_source = Column(Text)