# ... existing imports ...
from models.year_2024.jo_elsevier_excel import JOMetaElsevierExcelModel  # 假設我們有這個模型
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
import pandas as pd
import numpy as np
from db import get_async_db
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, insert, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import SQLAlchemyError, ProgrammingError
from tempfile import NamedTemporaryFile
import os
import logging
import math
import re

router = APIRouter()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def safe_string(value):
    return str(value).strip() if value is not None else ''

def safe_float(value):
    try:
        return float(value) if value is not None and not math.isnan(value) else None
    except ValueError:
        return None

def is_valid_issn(issn):
    # 移除所有非數字和 'X' 字符
    issn = re.sub(r'[^0-9X]', '', issn)
    return len(issn) == 8 and issn[:-1].isdigit() and (issn[-1].isdigit() or issn[-1] == 'X')

async def process_elsevier_data(df: pd.DataFrame, db_session: AsyncSession):
    total_rows = len(df)
    processed_rows = 0
    skipped_rows = 0
    error_rows = 0
    row_results = []

    for index, row in df.iterrows():
        row_result = {"row": index + 2, "status": "Unknown", "message": ""}
        try:
            issn = safe_string(row.get('ISSN', ''))
            
            if not issn or not is_valid_issn(issn):
                row_result["status"] = "Skipped"
                row_result["message"] = f"Invalid ISSN: {issn}"
                skipped_rows += 1
                row_results.append(row_result)
                continue
            
            issn = issn.replace('-', '')
            
            data = {
                'issn': issn,
                'title': safe_string(row.get('Title')),
                'business_model': safe_string(row.get('Business model')),
                'fee_usd': safe_float(row.get('USD')),
                'fee_eur': safe_float(row.get('EUR')),
                'fee_gbp': safe_float(row.get('GBP')),
                'fee_jpy': safe_float(row.get('JPY'))
            }

            # 檢查是否所有必要的字段都有值
            if not all([data['issn'], data['title'], data['business_model']]):
                row_result["status"] = "Skipped"
                row_result["message"] = f"Missing required data: ISSN={data['issn']}, Title={data['title']}, Business model={data['business_model']}"
                skipped_rows += 1
                row_results.append(row_result)
                continue

            stmt = select(JOMetaElsevierExcelModel).where(JOMetaElsevierExcelModel.issn == issn)
            result = await db_session.execute(stmt)
            existing_record = result.scalar_one_or_none()

            if existing_record:
                stmt = update(JOMetaElsevierExcelModel).where(JOMetaElsevierExcelModel.issn == issn).values(data)
            else:
                stmt = insert(JOMetaElsevierExcelModel).values(data)

            await db_session.execute(stmt)
            await db_session.commit()  # 立即提交每個成功的操作
            
            processed_rows += 1
            row_result["status"] = "Processed"
            row_result["message"] = "Successfully processed"
            
        except Exception as e:
            await db_session.rollback()  # 發生錯誤時回滾事務
            row_result["status"] = "Error"
            row_result["message"] = f"Error: {str(e)}"
            logger.error(f"Error processing row {index + 2}: {str(e)}", exc_info=True)
            error_rows += 1

        row_results.append(row_result)

    return {
        "total_rows": total_rows,
        "processed_rows": processed_rows,
        "skipped_rows": skipped_rows,
        "error_rows": error_rows,
        "row_results": row_results  # 返回所有行的結果
    }

@router.post('/upload_elsevier_excel', tags=["ELSEVIER EXCEL"])
async def upload_elsevier_excel_fee(
    file: UploadFile = File(...),
    db_session: AsyncSession = Depends(get_async_db)
):
    tmp_path = None
    try:
        if not file.filename.endswith((".xlsx", ".xls")):
            raise HTTPException(
                status_code=400,
                detail="Only Excel files (.xlsx, .xls) are allowed."
            )

        with NamedTemporaryFile(delete=False) as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name

        # 讀取 Excel 文件，不指定 header
        df = pd.read_excel(tmp_path, header=None)
        
        # 打印前幾行的原始數據
        logger.info(f"First 5 rows of raw data:\n{df.head().to_string()}")
        
        # 找到包含 'ISSN' 的行
        issn_row = df[df.apply(lambda row: 'ISSN' in row.values, axis=1)].index[0]
        
        # 找到包含 'USD' 的行
        usd_row = df[df.apply(lambda row: 'USD' in row.values, axis=1)].index[0]
        
        logger.info(f"ISSN row: {issn_row}, USD row: {usd_row}")
        logger.info(f"ISSN row content: {df.iloc[issn_row].to_string()}")
        logger.info(f"USD row content: {df.iloc[usd_row].to_string()}")
        
        # 直接使用這兩行的值作為列名
        columns = []
        for col in range(df.shape[1]):
            if pd.notna(df.iloc[issn_row, col]):
                columns.append(df.iloc[issn_row, col])
            elif pd.notna(df.iloc[usd_row, col]):
                columns.append(df.iloc[usd_row, col])
            else:
                columns.append(f"Column_{col}")

        # 設置列名並刪除不需要的行
        df.columns = columns
        df = df.iloc[usd_row + 1:].reset_index(drop=True)

        # 重命名列以確保一致性
        column_mapping = {
            'ISSN': 'ISSN',
            'Title': 'Title',
            'Business model': 'Business model',
            'List price *': 'USD',  # 將 'List price *' 映射到 'USD'
            'EUR': 'EUR',
            'GBP': 'GBP',
            'JPY': 'JPY'
        }
        df = df.rename(columns=column_mapping)

        logger.info(f"Final columns: {df.columns.tolist()}")
        logger.info(f"First 5 rows of processed data:\n{df.head().to_string()}")

        # 移除任何空白列
        df = df.dropna(how='all', axis=1)

        # 檢查必要的列是否存在
        required_columns = ['ISSN', 'Title', 'Business model', 'USD', 'EUR', 'GBP', 'JPY']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            raise HTTPException(
                status_code=400,
                detail=f"Missing required columns: {', '.join(missing_columns)}"
            )

        result = await process_elsevier_data(df, db_session)
        
        return {
            "message": "Elsevier APC price list data processed successfully.",
            "details": result
        }
    except Exception as e:
        logger.error(f"An error occurred: {str(e)}", exc_info=True)
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)