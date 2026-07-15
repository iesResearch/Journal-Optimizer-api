from sqlalchemy import Column, Integer, String,Boolean,PrimaryKeyConstraint
from sqlalchemy.dialects.postgresql import JSONB
from db import Base


class JOMetaModel(Base):
    __tablename__ = "jo_meta"
    id = Column(Integer, primary_key=True, autoincrement=True)
    total = Column(Integer)
    scholarly_citations_count = Column(Integer)
    obj_metadata = Column(JSONB)
    is_open_access = Column(Boolean)
    lens_id = Column(String)
    issn = Column(String)
    # __table_args__ = (
    #     PrimaryKeyConstraint('issn', 'lens_id'),  # 联合主键
    # )
