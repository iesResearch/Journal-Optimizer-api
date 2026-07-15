from fastapi import APIRouter, Depends, HTTPException, status,UploadFile, File
import pandas as pd
from db import get_async_db
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from models.jo_all_excel import JOAllExcelDataModel
from models.year_2024.jo_icr import JOMetaInternationalCollaborationRateModel
from tempfile import NamedTemporaryFile
from sqlalchemy import update, or_, text
from typing import List, Optional
import json
router = APIRouter()

@router.get('/process_international_collaboration', tags=["ICR"])
async def process_international_collaboration(db_session: AsyncSession = Depends(get_async_db)):
    query = text("SELECT issn, lens_id, authors FROM mv_article_authors")
    result = await db_session.execute(query)
    results = result.fetchall()
    
    processed_data = []
    total_records = len(results)
    
    for index, row in enumerate(results):
        # 顯示處理進度
        if index % 100 == 0:  # 每處理100條記錄顯示一次進度
            print(f"Processing record {index + 1} of {total_records}")
        
        issn, lens_id, authors_json = row
        authors = json.loads(authors_json)
        
        country_codes = set()
        for author in authors:
            for affiliation in author.get('affiliations', []):
                if 'country_code' in affiliation:
                    country_codes.add(affiliation['country_code'])
        
        is_international = len(country_codes) > 1
        
        new_record = JOMetaInternationalCollaborationRateModel(
            issn=issn,
            lens_id=lens_id,
            is_international_collaboration=is_international,
            affiliations_country=','.join(country_codes)
        )
        
        merged_record = await db_session.merge(new_record)
        processed_data.append(merged_record.dict())
    
    try:
        await db_session.commit()
        print(f"Processed all {total_records} records successfully.")
    except Exception as e:
        await db_session.rollback()
        raise HTTPException(status_code=500, detail=f"Error inserting/updating data: {str(e)}")
    
    return processed_data