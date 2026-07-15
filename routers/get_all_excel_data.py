from fastapi import APIRouter, Depends, HTTPException, status,UploadFile, File
import pandas as pd
from db import get_async_db
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from models.jo_all_excel import JOAllExcelDataModel
from tempfile import NamedTemporaryFile
from sqlalchemy import update, or_
import ftfy  # 新增：用於自動修復亂碼
from typing import Optional  # 新增：用於可選參數
from pydantic import BaseModel  # 新增：用於API回應模型
router = APIRouter()
@router.post("/upload_excel_data", tags=["Upload Excel"])
async def upload_excel(file: UploadFile = File(...), db_session: AsyncSession = Depends(get_async_db)):
    if not file.filename.endswith((".xlsx","xls","csv")):
            raise HTTPException(status_code=400, detail="Only Excel files (.xlsx) are allowed.")
    try:
        with NamedTemporaryFile(delete=False) as temp_file:
            temp_file.write(await file.read())
            temp_file.seek(0)  # 将文件指针移回文件开头
            df = pd.read_excel(temp_file)
    except Exception as e:
        print("An error occurred:", e)
        raise HTTPException(status_code=500,
                            detail="An error occurred while saving or reading the file. "
                                    "Please check the file or close the file in use.")
    # all_excel_column = df[['Rank','Title','Type','Issn','Fixed_ISBN','SJR','SJR Best Quartile','Country','Region','Publisher','Coverage','Categories','Areas']]
    # 2024
    # print("Columns in the uploaded file:", df.columns.tolist())
    # 移除Fixed_ISBN
    all_excel_column = df[['Rank','Title','Type','Issn','SJR','SJR Best Quartile','Country','Region','Publisher','Coverage','Categories','Areas']]
    missing_columns = set(all_excel_column) - set(df.columns)
    if missing_columns:
        raise HTTPException(status_code=400, detail=f"Excel文件缺少以下列：{', '.join(missing_columns)}")
    ex_links = []
    existing_issn_codes = set()
    for _, row in all_excel_column.iterrows():
        # print(row["Fixed_ISBN"])
        # print(row)
        ex_issn_value = str(row["Issn"])
        if ',' in ex_issn_value:
            ex_issn_values = ex_issn_value.split(', ')
            ex_issn = ex_issn_values[0].strip()  # Ensure leading/trailing spaces are removed
            ex_issn2 = ex_issn_values[1].strip() if len(ex_issn_values) > 1 else None
            ex_issn_code = ex_issn_values[0].strip()
        else:
            ex_issn = ex_issn_value.strip()  # Ensure leading/trailing spaces are removed
            ex_issn2 = None
            ex_issn_code = ex_issn_value.strip()
        if ex_issn_code in existing_issn_codes:
            continue  # 跳過寫入重複的資料
        existing_issn_codes.add(ex_issn_code)
        # 檢查是否已存在相同的 (DB重複)

        existing_issn = await db_session.execute(
        select(JOAllExcelDataModel).filter(
            or_(JOAllExcelDataModel.fix_issn == ex_issn, JOAllExcelDataModel.fix_issn == ex_issn2)
        )
    )
        existing_issn = existing_issn.scalar_one_or_none()
        if existing_issn:
                existing_issn.jo_rank=str(row["Rank"]),
                existing_issn.title=str(row["Title"]),
                existing_issn.jo_type=str(row["Type"]),
                existing_issn.issn = ex_issn
                existing_issn.issn2 = ex_issn2
                existing_issn.fix_issn=ex_issn,
                existing_issn.sjr=str(row["SJR"]),
                existing_issn.sjr_best_quartile=str(row["SJR Best Quartile"]),
                existing_issn.country=str(row["Country"]),
                existing_issn.region=str(row["Region"]),
                existing_issn.publisher=str(row["Publisher"]),
                existing_issn.coverage=str(row["Coverage"]),
                existing_issn.categories=str(row["Categories"]),
                existing_issn.areas=str(row["Areas"])
        else:
            ex_link = JOAllExcelDataModel(jo_rank=str(row["Rank"]),title=str(row['Title']),jo_type=str(row['Type']),issn=ex_issn,
                issn2=ex_issn2,fix_issn=ex_issn,sjr=str(row['SJR']),sjr_best_quartile=str(row['SJR Best Quartile']),country=str(row['Country']),region=str(row['Region']),publisher=str(row['Publisher']),coverage=str(row['Coverage']),categories=str(row['Categories']),areas=str(row['Areas']))
            ex_links.append(ex_link)
            
        # Write to the database
    for ex_link in ex_links:
        db_session.add(ex_link)
    
    await db_session.commit()

# 新增：API回應模型
class FixEncodingResponse(BaseModel):
    total_checked: int
    fixed_count: int
    fixed_items: list

@router.post("/fix_encoding", tags=["Fix Encoding"])
async def fix_encoding(issn: Optional[str] = None, db_session: AsyncSession = Depends(get_async_db)):
    """
    修復資料庫中的編碼問題（亂碼）。
    
    - 如果提供 issn，只檢查該特定 issn 的資料
    - 如果不提供 issn，檢查所有資料
    
    使用多種方法修復因編碼錯誤導致的亂碼：
    1. 先嘗試使用 ftfy 自動修復
    2. 如果無效，嘗試各種特定的編碼轉換方法
    """
    try:
        # 準備查詢
        if issn:
            query = select(JOAllExcelDataModel).filter(
                or_(JOAllExcelDataModel.fix_issn == issn, 
                    JOAllExcelDataModel.issn == issn, 
                    JOAllExcelDataModel.issn2 == issn)
            )
        else:
            query = select(JOAllExcelDataModel)
        
        result = await db_session.execute(query)
        all_records = result.scalars().all()
        
        if not all_records:
            if issn:
                raise HTTPException(status_code=404, detail=f"找不到ISSN為 {issn} 的記錄")
            else:
                raise HTTPException(status_code=404, detail="資料庫中沒有記錄")
        
        # 紀錄修正的資料
        fixed_count = 0
        fixed_items = []
        
        # 擴展編碼修復函數
        def fix_encoding_text(text):
            if not text:
                return text
                
            # 方法1: 使用ftfy自動修復
            fixed = ftfy.fix_text(text)
            if fixed != text:
                return fixed
                
            # 方法2: 特定編碼轉換 - Latin1 to UTF-8
            try:
                latin1_fixed = text.encode('latin1').decode('utf-8')
                if '' not in latin1_fixed and latin1_fixed != text:
                    return latin1_fixed
            except:
                pass
                
            # 方法3: 特定編碼轉換 - Windows-1252 to UTF-8
            try:
                win_fixed = text.encode('cp1252').decode('utf-8')
                if '' not in win_fixed and win_fixed != text:
                    return win_fixed
            except:
                pass
                
            # 方法4: 特定編碼轉換 - CP437 to UTF-8
            # 特別針對 "M├╝" 這類亂碼
            try:
                cp437_fixed = text.encode('cp437').decode('utf-8')
                if '' not in cp437_fixed and cp437_fixed != text:
                    return cp437_fixed
            except:
                pass
                
            # 方法5: 手動替換已知的特定亂碼
            known_errors = {
                '├╝': 'ü',
                '├ö': 'ö',
                '├ç': 'ç',
                '─▒': 'ı',
                '─░': 'İ',
                '├Å': 'Ş',
                '├č': 'ğ',
                '├░': 'ı'
            }
            
            result = text
            for error, correct in known_errors.items():
                result = result.replace(error, correct)
                
            if result != text:
                return result
                
            # 如果上述方法都無效，返回原始文本
            return text
        
        # 檢查每一筆資料的每個可能包含文字的欄位
        for record in all_records:
            record_fixed = False
            changes = {}
            
            # 檢查並修正 title 欄位
            if record.title:
                fixed_title = fix_encoding_text(record.title)
                if fixed_title != record.title:
                    changes['title'] = {'before': record.title, 'after': fixed_title}
                    record.title = fixed_title
                    record_fixed = True
            
            # 檢查並修正 publisher 欄位
            if record.publisher:
                fixed_publisher = fix_encoding_text(record.publisher)
                if fixed_publisher != record.publisher:
                    changes['publisher'] = {'before': record.publisher, 'after': fixed_publisher}
                    record.publisher = fixed_publisher
                    record_fixed = True
            
            # 檢查並修正 country 欄位
            if record.country:
                fixed_country = fix_encoding_text(record.country)
                if fixed_country != record.country:
                    changes['country'] = {'before': record.country, 'after': fixed_country}
                    record.country = fixed_country
                    record_fixed = True
            
            # 檢查並修正 region 欄位
            if record.region:
                fixed_region = fix_encoding_text(record.region)
                if fixed_region != record.region:
                    changes['region'] = {'before': record.region, 'after': fixed_region}
                    record.region = fixed_region
                    record_fixed = True
            
            # 檢查並修正 categories 欄位
            if record.categories:
                fixed_categories = fix_encoding_text(record.categories)
                if fixed_categories != record.categories:
                    changes['categories'] = {'before': record.categories, 'after': fixed_categories}
                    record.categories = fixed_categories
                    record_fixed = True
            
            # 檢查並修正 areas 欄位
            if record.areas:
                fixed_areas = fix_encoding_text(record.areas)
                if fixed_areas != record.areas:
                    changes['areas'] = {'before': record.areas, 'after': fixed_areas}
                    record.areas = fixed_areas
                    record_fixed = True
            
            if record_fixed:
                fixed_count += 1
                fixed_items.append({
                    'id': record.id,
                    'issn': record.fix_issn,
                    'changes': changes
                })
        
        if fixed_count > 0:
            # 提交修改
            await db_session.commit()
        
        # 回傳結果
        return FixEncodingResponse(
            total_checked=len(all_records),
            fixed_count=fixed_count,
            fixed_items=fixed_items
        )
    
    except Exception as e:
        # 發生錯誤時回滾
        await db_session.rollback()
        raise HTTPException(status_code=500, detail=f"修正亂碼時發生錯誤: {str(e)}")
