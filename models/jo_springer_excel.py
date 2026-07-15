from sqlalchemy import Column, String, Integer,Boolean
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class JOSpringerExcelDataModel(Base):
    __tablename__ = 'jo_meta_springer_excel_data'
    id = Column(Integer, primary_key=True, autoincrement=True)
    issn = Column(String)
    license = Column(String)
    fee_usd = Column(String)
    fee_eur = Column(String)
    fee_gbp = Column(String)