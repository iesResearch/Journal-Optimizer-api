from sqlalchemy import Column, String, Integer,Boolean
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class JOMetaExternalLinkModel(Base):
    __tablename__ = 'jo_meta_external_link'
    id = Column(Integer, primary_key=True,autoincrement=True)
    sourceid = Column(String)
    issn = Column(String)
    issn2 = Column(String)
    homepage = Column(String)
    romeo_link = Column(String)
    doaj_link = Column(String)
    error_status = Column(Boolean, default=False)
    error_message = Column(String)
    # 2024
    sjr_link = Column(String)
    embed_sjr = Column(String)
    scope = Column(String)
    # 新增欄位
    sinta_link = Column(String)
    j_stage_link = Column(String)
    
    sjr_homepage = Column(String)
    sjr_how_to_publish_in_this_journal = Column(String)
    dergipark_link = Column(String)
    trdizin_link = Column(String)
    email = Column(String)

