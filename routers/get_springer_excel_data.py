from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
import pandas as pd
from db import get_async_db
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, insert, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import SQLAlchemyError, ProgrammingError
from models.year_2024.jo_springer_excel import JOMetaSpringerFullOpen, JOMetaSpringerHybrid
from tempfile import NamedTemporaryFile
import os
import traceback
import logging
import math

router = APIRouter()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def find_header_row(file):
    # Read the first few rows of the Excel file
    df_sample = pd.read_excel(file, nrows=10, header=None)
    
    # Define the expected column names for both 2023 and 2024 formats
    expected_columns_2023_hybrid = ['Journal ID', 'Journal Title', 'eISSN', 'Imprint', "EUR '23", "USD '23", "GBP '23", 'Website']
    expected_columns_2024_hybrid = ['Journal title', 'eISSN', 'Imprint', "EUR '24", "USD '24", "GBP '24"]
    expected_columns_2023_open = ['Journal ID', 'Journal Title', 'eISSN', 'Imprint', "EUR '23", "USD '23", "GBP '23", 'Website']
    expected_columns_2024_open = ['Journal title', 'eISSN', 'Imprint', "EUR '24", "USD '24", "GBP '24", 'Website']
    
    for i in range(len(df_sample)):
        row_values = df_sample.iloc[i].astype(str).values
        row_values_lower = [str(val).lower() for val in row_values]
        
        if all(col.lower() in row_values_lower for col in expected_columns_2023_hybrid):
            return i, '2023'
        if all(col.lower() in row_values_lower for col in expected_columns_2024_hybrid):
            return i, '2024'
        if all(col.lower() in row_values_lower for col in expected_columns_2023_open):
            return i, '2023'
        if all(col.lower() in row_values_lower for col in expected_columns_2024_open):
            return i, '2024'
    
    # If no matching row is found, print the first few rows for debugging
    logger.error("Could not find the header row. First few rows of the Excel file:")
    for i in range(min(10, len(df_sample))):
        logger.error(f"Row {i}: {df_sample.iloc[i].values.tolist()}")
    return None, None

def safe_float(value):
    if pd.isna(value) or value == 'see website':
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None

def safe_string(value):
    if pd.isna(value) or value == '' or (isinstance(value, float) and math.isnan(value)):
        return None
    return str(value)

async def process_2023_data(df: pd.DataFrame, db_session: AsyncSession, is_hybrid: bool):
    total_rows = len(df)
    processed_rows = 0
    skipped_rows = 0
    error_rows = 0
    row_results = []

    Model = JOMetaSpringerHybrid if is_hybrid else JOMetaSpringerFullOpen

    for index, row in df.iterrows():
        row_result = {"row": index + 1, "status": "Unknown", "message": ""}
        try:
            eissn = str(row.get('eISSN', ''))
            
            if not eissn:
                row_result["status"] = "Skipped"
                row_result["message"] = "Missing eISSN"
                skipped_rows += 1
                continue
            
            fix_eissn = ''.join(eissn.split('-')) if '-' in eissn else eissn
            
            data = {
                'issn': fix_eissn,
                'imprint': safe_string(row.get('Imprint')),
                'fee_eur': safe_float(row.get("EUR '23")),
                'fee_usd': safe_float(row.get("USD '23")),
                'fee_gbp': safe_float(row.get("GBP '23")),
                'website': safe_string(row.get('Website'))
            }

            stmt = select(Model).where(Model.issn == fix_eissn)
            result = await db_session.execute(stmt)
            existing_record = result.scalar_one_or_none()

            if existing_record:
                stmt = update(Model).where(Model.issn == fix_eissn).values(data)
            else:
                stmt = insert(Model).values(data)

            await db_session.execute(stmt)
            await db_session.commit()
            processed_rows += 1
            row_result["status"] = "Processed"
            row_result["message"] = "Successfully processed"
            
        except Exception as e:
            await db_session.rollback()
            row_result["status"] = "Error"
            row_result["message"] = f"Error: {str(e)}"
            logger.error(f"Error processing row {index + 1}: {str(e)}", exc_info=True)
            error_rows += 1

        row_results.append(row_result)

    return {
        "total_rows": total_rows,
        "processed_rows": processed_rows,
        "skipped_rows": skipped_rows,
        "error_rows": error_rows,
        "row_results": row_results
    }

async def process_2024_data(df: pd.DataFrame, db_session: AsyncSession, is_hybrid: bool):
    total_rows = len(df)
    processed_rows = 0
    skipped_rows = 0
    error_rows = 0
    row_results = []
    
    data_to_insert = []
    
    Model = JOMetaSpringerHybrid if is_hybrid else JOMetaSpringerFullOpen
    
    for index, row in df.iterrows():
        row_result = {"row": index + 1, "status": "Unknown", "message": ""}
        try:
            eissn = str(row.get('eISSN', ''))
            if not eissn:
                row_result["status"] = "Skipped"
                row_result["message"] = "Missing eISSN"
                skipped_rows += 1
                continue
            
            fix_eissn = ''.join(eissn.split('-'))
            imprint = safe_string(row.get('Imprint'))
            fee_eur = safe_float(row.get("EUR '24"))
            fee_usd = safe_float(row.get("USD '24"))
            fee_gbp = safe_float(row.get("GBP '24"))
            website = safe_string(row.get('Website')) if 'Website' in row else None

            data_to_insert.append({
                'issn': fix_eissn,
                'imprint': imprint,
                'fee_eur': fee_eur,
                'fee_usd': fee_usd,
                'fee_gbp': fee_gbp,
                'website': website
            })
            
            processed_rows += 1
            row_result["status"] = "Processed"
            row_result["message"] = "Successfully processed"
            
        except Exception as e:
            row_result["status"] = "Error"
            row_result["message"] = f"Error: {str(e)}"
            logger.error(f"Error processing row {index + 1}: {str(e)}", exc_info=True)
            error_rows += 1
        
        row_results.append(row_result)
    
    try:
        for data in data_to_insert:
            stmt = select(Model).where(Model.issn == data['issn'])
            result = await db_session.execute(stmt)
            existing_record = result.scalar_one_or_none()
            
            if existing_record:
                stmt = update(Model).where(Model.issn == data['issn']).values(
                    imprint=data['imprint'],
                    fee_eur=data['fee_eur'],
                    fee_usd=data['fee_usd'],
                    fee_gbp=data['fee_gbp'],
                    website=data['website']
                )
            else:
                stmt = insert(Model).values(data)
            
            await db_session.execute(stmt)
        
        await db_session.commit()
        
    except SQLAlchemyError as e:
        await db_session.rollback()
        logger.error(f"Database error: {str(e)}")
        for result in row_results:
            if result["status"] == "Processed":
                result["status"] = "Failed"
                result["message"] = f"Database commit error: {str(e)}"
        error_rows = len([r for r in row_results if r["status"] == "Failed"])
        raise

    return {
        "total_rows": total_rows,
        "processed_rows": processed_rows,
        "skipped_rows": skipped_rows,
        "error_rows": error_rows,
        "row_results": row_results
    }

@router.post('/upload_springer_excel', tags=["SPRINGER EXCEL"])
async def upload_springer_excel_fee(
    file: UploadFile = File(...),
    is_hybrid: bool = Form(...),
    db_session: AsyncSession = Depends(get_async_db)
):
    tmp_path = None
    try:
        if not file.filename.endswith((".xlsx", ".xls")):
            raise HTTPException(
                status_code=400,
                detail="Only Excel files (.xlsx, .xls) are allowed."
            )

        # Save the uploaded file temporarily
        with NamedTemporaryFile(delete=False) as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name

        # Find the header row
        header_row, year = find_header_row(tmp_path)
        
        if header_row is None:
            raise ValueError("Could not find the header row in the Excel file. Please check the file format.")

        # Read the Excel file with the correct header row
        df = pd.read_excel(tmp_path, header=header_row)

        # Process data based on the year
        if year == '2024':
            result = await process_2024_data(df, db_session, is_hybrid)
        else:
            result = await process_2023_data(df, db_session, is_hybrid)
        
        journal_type = "hybrid" if is_hybrid else "full open"
        return {
            "message": f"Springer Nature {journal_type} Journals List data for {year} processed successfully.",
            "details": result
        }
    except Exception as e:
        logger.error(f"An error occurred: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)