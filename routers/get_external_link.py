from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, BackgroundTasks
import pandas as pd
from db import get_async_db
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from models.jo_external_link import JOMetaExternalLinkModel
from models.jo_springer_excel import JOSpringerExcelDataModel
from tempfile import NamedTemporaryFile
import os
import requests
from sqlalchemy import update, and_, or_, insert, delete, text
from bs4 import BeautifulSoup
from typing import Optional
import httpx
from models.jo_all_excel import JOAllExcelDataModel
from models.year_2024.jo_apc import JOMetaAPCModel
import logging
import asyncio
from tqdm import tqdm
import ftfy
from fastapi.responses import StreamingResponse
import io



router = APIRouter()

@router.post("/upload_excel_to_external_link_table_by_jstage", tags=["External Link"])
async def upload_excel_to_external_link_table_by_jstage(
    file: UploadFile = File(...),
    db_session: AsyncSession = Depends(get_async_db)
):
    if not file.filename.endswith((".xlsx", "xls", "csv")):
        raise HTTPException(
            status_code=400,
            detail="Only Excel files (.xlsx) are allowed."
        )
    try:
        with NamedTemporaryFile(delete=False) as temp_file:
            temp_file.write(await file.read())
            temp_file.seek(0)
            df = pd.read_excel(temp_file)
    except Exception as e:
        print("An error occurred:", e)
        raise HTTPException(
            status_code=500,
            detail="An error occurred while saving or reading the file. "
                   "Please check the file or close the file in use."
        )
    need_data = df[['Sourceid', 'Issn', 'J-STAGE URL']]
    ex_links = []
    existing_issn_codes = set()
    for _, row in need_data.iterrows():
        ex_issn_value = row["Issn"]
        if pd.isna(ex_issn_value):
            continue  # Skip this row if ISSN is NaN
        ex_issn_value = str(ex_issn_value)

        if ',' in ex_issn_value:
            ex_issn_values = ex_issn_value.split(', ')
            ex_issn_code = ex_issn_values[0].strip()
            ex_issn_code2 = ex_issn_values[1].strip() if len(ex_issn_values) > 1 else None
        else:
            ex_issn_code = ex_issn_value.strip()
            ex_issn_code2 = None

        if ex_issn_code in existing_issn_codes:
            continue
        existing_issn_codes.add(ex_issn_code)
        existing_issn = await db_session.execute(
            select(JOMetaExternalLinkModel).filter(
                JOMetaExternalLinkModel.issn == ex_issn_code
            )
        )
        existing_issn = existing_issn.scalar_one_or_none()
        if existing_issn:
            j_stage_url = row.get("J-STAGE URL")
            if pd.isna(j_stage_url):
                j_stage_url = None
            
            existing_issn.sourceid = str(row["Sourceid"])
            existing_issn.issn = ex_issn_code
            existing_issn.issn2 = ex_issn_code2
            existing_issn.homepage = existing_issn.homepage
            existing_issn.romeo_link = existing_issn.romeo_link
            existing_issn.doaj_link = existing_issn.doaj_link
            existing_issn.j_stage_link = j_stage_url
        else:
            j_stage_url = row.get("J-STAGE URL")
            if pd.isna(j_stage_url):
                j_stage_url = None
            
            ex_link = JOMetaExternalLinkModel(
                sourceid=str(row["Sourceid"]),
                issn=ex_issn_code,
                issn2=ex_issn_code2,
                j_stage_link=j_stage_url
            )
            ex_links.append(ex_link)
    for ex_link in ex_links:
        db_session.add(ex_link)
    await db_session.commit()


@router.post("/upload_excel_to_external_link_table_by_sinta", tags=["External Link"])
async def upload_excel_to_external_link_table_by_sinta(
    file: UploadFile = File(...),
    db_session: AsyncSession = Depends(get_async_db)
):
    if not file.filename.endswith((".xlsx", "xls", "csv")):
        raise HTTPException(
            status_code=400,
            detail="Only Excel files (.xlsx) are allowed."
        )
    try:
        with NamedTemporaryFile(delete=False) as temp_file:
            temp_file.write(await file.read())
            temp_file.seek(0)
            df = pd.read_excel(temp_file)
    except Exception as e:
        print("An error occurred:", e)
        raise HTTPException(
            status_code=500,
            detail="An error occurred while saving or reading the file. "
                   "Please check the file or close the file in use."
        )
    need_data = df[['Sourceid', 'Issn', 'SINTA URL']]
    ex_links = []
    existing_issn_codes = set()
    for _, row in need_data.iterrows():
        ex_issn_value = row["Issn"]
        if pd.isna(ex_issn_value):
            continue  # Skip this row if ISSN is NaN
        ex_issn_value = str(ex_issn_value)

        if ',' in ex_issn_value:
            ex_issn_values = ex_issn_value.split(', ')
            ex_issn_code = ex_issn_values[0].strip()
            ex_issn_code2 = ex_issn_values[1].strip() if len(ex_issn_values) > 1 else None
        else:
            ex_issn_code = ex_issn_value.strip()
            ex_issn_code2 = None

        if ex_issn_code in existing_issn_codes:
            continue
        existing_issn_codes.add(ex_issn_code)
        existing_issn = await db_session.execute(
            select(JOMetaExternalLinkModel).filter(
                JOMetaExternalLinkModel.issn == ex_issn_code
            )
        )
        existing_issn = existing_issn.scalar_one_or_none()
        if existing_issn:
            sinta_url = row.get("SINTA URL")
            if pd.isna(sinta_url):
                sinta_url = None
            
            existing_issn.sourceid = str(row["Sourceid"])
            existing_issn.issn = ex_issn_code
            existing_issn.issn2 = ex_issn_code2
            existing_issn.homepage = existing_issn.homepage
            existing_issn.romeo_link = existing_issn.romeo_link
            existing_issn.doaj_link = existing_issn.doaj_link
            existing_issn.sinta_link = sinta_url
        else:
            sinta_url = row.get("SINTA URL")
            if pd.isna(sinta_url):
                sinta_url = None
            
            ex_link = JOMetaExternalLinkModel(
                sourceid=str(row["Sourceid"]),
                issn=ex_issn_code,
                issn2=ex_issn_code2,
                sinta_link=sinta_url
            )
            ex_links.append(ex_link)
    for ex_link in ex_links:
        db_session.add(ex_link)
    await db_session.commit()



@router.post("/upload_excel_to_external_link_table", tags=["External Link"])
async def upload_excel(
    file: UploadFile = File(...),
    db_session: AsyncSession = Depends(get_async_db)
):
    """
    Upload Excel file to external link table.
    Will reject if sourceid already exists in the database.
    
    Required Excel columns:
    - Sourceid
    - Issn
    """
    # 1. 檢查檔案格式
    if not file.filename.endswith((".xlsx", "xls", "csv")):
        raise HTTPException(
            status_code=400,
            detail="Only Excel files (.xlsx) are allowed."
        )

    # 2. 讀取 Excel
    try:
        with NamedTemporaryFile(delete=False) as temp_file:
            temp_file.write(await file.read())
            temp_file.seek(0)
            df = pd.read_excel(temp_file)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error reading file: {str(e)}"
        )

    # 3. 檢查必要欄位
    required_columns = {'Sourceid', 'Issn'}
    if not required_columns.issubset(df.columns):
        raise HTTPException(
            status_code=400,
            detail=f"Missing required columns: {required_columns - set(df.columns)}"
        )

    need_data = df[['Sourceid', 'Issn']]
    processed_sourceids = set()
    total = len(need_data)
    results = {
        "total": total,
        "new": 0,
        "rejected": 0,
        "skipped": 0,
        "errors": 0
    }

    # 添加進度顯示
    print(f"Starting to process {total} records...")
    
    for index, row in need_data.iterrows():
        try:
            # 每處理100筆顯示一次進度
            if (index + 1) % 100 == 0:
                print(f"Processing: {index + 1}/{total} records")
            
            sourceid = str(row["Sourceid"])
            
            # 檢查是否處理過相同的 sourceid
            if sourceid in processed_sourceids:
                results["skipped"] += 1
                continue
            
            processed_sourceids.add(sourceid)

            # 檢查 sourceid 是否已存在於資料庫
            existing_record = await db_session.execute(
                select(JOMetaExternalLinkModel).filter(
                    JOMetaExternalLinkModel.sourceid == sourceid
                )
            )
            existing_record = existing_record.scalar_one_or_none()

            if existing_record:
                results["rejected"] += 1
                continue  # 如果 sourceid 已存在，直接跳過

            # 處理 ISSN
            ex_issn_value = row["Issn"]
            if pd.isna(ex_issn_value):
                results["skipped"] += 1
                continue

            # 解析 ISSN
            ex_issn_value = str(ex_issn_value)
            if ',' in ex_issn_value:
                ex_issn_values = ex_issn_value.split(', ')
                ex_issn_code = ex_issn_values[0].strip()
                ex_issn_code2 = ex_issn_values[1].strip() if len(ex_issn_values) > 1 else None
            else:
                ex_issn_code = ex_issn_value.strip()
                ex_issn_code2 = None

            # 創建新記錄
            new_record = JOMetaExternalLinkModel(
                sourceid=sourceid,
                issn=ex_issn_code,
                issn2=ex_issn_code2
            )
            db_session.add(new_record)
            results["new"] += 1

        except Exception as e:
            results["errors"] += 1
            print(f"Error processing row {index + 1}: {str(e)}")
            continue

    print(f"Completed processing all {total} records")
    await db_session.commit()

    message = "Upload completed successfully"
    if results["rejected"] > 0:
        message = f"Upload completed. {results['rejected']} records were rejected due to existing sourceids"

    return {
        "message": message,
        "results": results,
        "note": "For external links scraping, please use the scrape_ex_link endpoint"
    }

def parse_issn(issn_value: str) -> tuple[str, Optional[str]]:
    """Parse ISSN string into primary and secondary ISSN"""
    if ',' in issn_value:
        issn_values = issn_value.split(', ')
        return issn_values[0].strip(), issn_values[1].strip() if len(issn_values) > 1 else None
    return issn_value.strip(), None


async def scrape_homepage(source_id: str) -> Optional[str]:
    url = f"https://www.scimagojr.com/journalsearch.php?q={source_id}&tip=sid&clean=0"

    async with httpx.AsyncClient() as client:
        response = await client.get(url)

        if response.status_code == 200:
            html_content = response.content
            soup = BeautifulSoup(html_content, 'html.parser')
            homepage_link = soup.find('a', {'id': 'question_journal'})
            if homepage_link is not None:
                return homepage_link.get('href')

    return None


async def scrape_romeo_link(issn: str) -> Optional[str]:
    issn_with_hyphen = '-'.join([issn[:4], issn[4:]])
    api_url = f"https://v2.sherpa.ac.uk/cgi/autocomplete/publication_title_abbreviation_and_issn?q={issn_with_hyphen}"
    async with httpx.AsyncClient() as client:
        response = await client.get(api_url)

        if response.status_code == 200:
            result = response.json()

            if result and 'publicationid' in result[0]:
                publication_id = result[0]['publicationid']
                return f"https://v2.sherpa.ac.uk/id/publication/{publication_id}"

    return None


async def scrape_doaj_link(issn: str) -> Optional[str]:
    issn_with_hyphen = '-'.join([issn[:4], issn[4:]])
    url = f"https://doaj.org/toc/{issn_with_hyphen}"

    async with httpx.AsyncClient() as client:
        response = await client.get(url)

        if response.status_code == 200:
            soup = BeautifulSoup(response.content, 'html.parser')

            if soup.find('h1', text='404 — Page not found!'):
                print("Page not found!")
            elif soup.find('h3', class_='label label--underlined', text='Publishing with this journal'):
                doaj_link = url
                print("DOAJ link:", doaj_link)
                return doaj_link
            else:
                print("Unexpected page content")

    return None


@router.get('/scrape_ex_link', tags=["External Link"])
async def scrape_ex_link(db_session: AsyncSession = Depends(get_async_db)):
    results = await db_session.execute(
        select(
            JOMetaExternalLinkModel.sourceid,
            JOMetaExternalLinkModel.issn,
            JOMetaExternalLinkModel.issn2,
            JOMetaExternalLinkModel.id
        )
        .distinct()
        .order_by(JOMetaExternalLinkModel.id.asc())
    )
    records = results.fetchall()

    async with httpx.AsyncClient(timeout=httpx.Timeout(10.0)) as client:
        for record in records:
            source_id, issn, issn2, _ = record

            try:
                homepage_url = await scrape_homepage(source_id)
                if homepage_url:
                    await db_session.execute(
                        update(JOMetaExternalLinkModel)
                        .where(JOMetaExternalLinkModel.sourceid == source_id)
                        .values(homepage=homepage_url)
                    )
                    await db_session.commit()
            except httpx.TimeoutException:
                await db_session.execute(
                    update(JOMetaExternalLinkModel)
                    .where(JOMetaExternalLinkModel.sourceid == source_id)
                    .values(
                        error_status=True,
                        error_message="Timeout error occurred"
                    )
                )
                await db_session.commit()

            try:
                romeo_link = await scrape_romeo_link(issn) or (issn2 and await scrape_romeo_link(issn2))
                if romeo_link:
                    await db_session.execute(
                        update(JOMetaExternalLinkModel)
                        .where(JOMetaExternalLinkModel.issn == issn)
                        .values(romeo_link=romeo_link)
                    )
                    await db_session.commit()
            except httpx.TimeoutException:
                await db_session.execute(
                    update(JOMetaExternalLinkModel)
                    .where(JOMetaExternalLinkModel.issn == issn)
                    .values(
                        error_status=True,
                        error_message="Timeout error occurred"
                    )
                )
                await db_session.commit()

            try:
                doaj_link = await scrape_doaj_link(issn) or (issn2 and await scrape_doaj_link(issn2))
                if doaj_link:
                    await db_session.execute(
                        update(JOMetaExternalLinkModel)
                        .where(JOMetaExternalLinkModel.issn == issn)
                        .values(doaj_link=doaj_link)
                    )
                    await db_session.commit()
            except httpx.TimeoutException:
                await db_session.execute(
                    update(JOMetaExternalLinkModel)
                    .where(JOMetaExternalLinkModel.issn == issn)
                    .values(
                        error_status=True,
                        error_message="Timeout error occurred"
                    )
                )
                await db_session.commit()

    print("Done!")


async def scrape_doaj_fees(issn: str) -> dict:
    """
    Scrape APC fees and license information from DOAJ and return them as a dictionary
    """
    issn_with_hyphen = '-'.join([issn[:4], issn[4:]])
    url = f"https://doaj.org/toc/{issn_with_hyphen}"
    print(f"Scraping fees from: {url}")
    
    result = {
        'USD': None,
        'GBP': None,
        'EUR': None,
        'raw': None,
        'license': None
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.get(url)

        if response.status_code == 200:
            soup = BeautifulSoup(response.content, 'html.parser')

            article_element = soup.find('article', class_='card card--with-icon')
            if article_element:
                # Look for license information
                license_text = None
                license_paragraph = article_element.find('p', string=lambda text: text and "This journal uses" in text)
                if license_paragraph:
                    license_strong = license_paragraph.find('strong')
                    if license_strong:
                        license_text = license_strong.text.strip()
                        result['license'] = license_text
                        print(f"Found license: {license_text}")
                
                # Look for the fee list
                fee_list = article_element.find('ul', class_='unstyled-list')
                
                if fee_list:
                    # Get all fee items
                    fee_items = fee_list.find_all('li')
                    all_fees = []
                    
                    for item in fee_items:
                        strong_element = item.find('strong', class_='label label--large')
                        if strong_element:
                            fee_text = strong_element.text.strip()
                            all_fees.append(fee_text)
                            
                            # Parse the fee and currency
                            parts = fee_text.split()
                            if len(parts) == 2:
                                try:
                                    amount = float(parts[0])
                                    currency = parts[1]
                                    
                                    if currency == 'USD':
                                        result['USD'] = amount
                                    elif currency == 'GBP':
                                        result['GBP'] = amount
                                    elif currency == 'EUR':
                                        result['EUR'] = amount
                                except ValueError:
                                    print(f"Could not parse fee: {fee_text}")
                    
                    # Store the raw fee text
                    if all_fees:
                        result['raw'] = ', '.join(all_fees)
                        print(f"Found fees: {result['raw']}")
                else:
                    # Check for a single fee
                    strong_element = article_element.find('strong', class_='label label--large')
                    if strong_element:
                        fee_text = strong_element.text.strip()
                        result['raw'] = fee_text
                        print(f"Found fee: {fee_text}")
                        
                        # Parse the fee and currency
                        parts = fee_text.split()
                        if len(parts) == 2:
                            try:
                                amount = float(parts[0])
                                currency = parts[1]
                                
                                if currency == 'USD':
                                    result['USD'] = amount
                                elif currency == 'GBP':
                                    result['GBP'] = amount
                                elif currency == 'EUR':
                                    result['EUR'] = amount
                            except ValueError:
                                print(f"Could not parse fee: {fee_text}")
            else:
                print("Article element not found")
        else:
            print(f"Error: {response.status_code}")
    
    return result


@router.get('/get_fees', tags=["External Link"])
async def get_fees(db_session: AsyncSession = Depends(get_async_db)):
    # Get all ISSNs from JOAllExcelDataModel with both fix_issn and issn2
    results = await db_session.execute(
        select(
            JOAllExcelDataModel.fix_issn,
            JOAllExcelDataModel.issn2
        )
        .distinct()
        .where(or_(
            JOAllExcelDataModel.fix_issn.isnot(None),
            JOAllExcelDataModel.issn2.isnot(None)
        ))
        .order_by(JOAllExcelDataModel.fix_issn.asc())
    )
    records = results.fetchall()
    
    total = len(records)
    processed = 0
    success = 0
    errors = 0
    
    print(f"Starting to process {total} journal records...")

    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0)) as client:
        for record in records:
            fix_issn, issn2 = record
            processed += 1
            
            if processed % 10 == 0:
                print(f"Progress: {processed}/{total} records processed")
            
            # Try with primary ISSN first
            if fix_issn:
                try:
                    # Scrape fees from DOAJ
                    fees = await scrape_doaj_fees(fix_issn)
                    
                    if fees['raw'] or fees['license']:
                        # Handle "no publication fees" case
                        if fees['raw'] and "no publication fees" in fees['raw'].lower():
                            fees['USD'] = 0
                            fees['EUR'] = 0
                            fees['GBP'] = 0
                            fees['raw'] = "No charge"
                        
                        # Check if record already exists in JOMetaAPCModel
                        existing = await db_session.execute(
                            select(JOMetaAPCModel)
                            .where(JOMetaAPCModel.issn == fix_issn)
                        )
                        existing_record = existing.scalar_one_or_none()
                        
                        if existing_record:
                            # Update existing record
                            await db_session.execute(
                                update(JOMetaAPCModel)
                                .where(JOMetaAPCModel.issn == fix_issn)
                                .values(
                                    fee_usd=fees['USD'],
                                    fee_eur=fees['EUR'],
                                    fee_gbp=fees['GBP'],
                                    apc=fees['raw'],
                                    license=fees['license']
                                )
                            )
                        else:
                            # Create new record
                            new_record = JOMetaAPCModel(
                                issn=fix_issn,
                                fee_usd=fees['USD'],
                                fee_eur=fees['EUR'],
                                fee_gbp=fees['GBP'],
                                apc=fees['raw'],
                                license=fees['license']
                            )
                            db_session.add(new_record)
                        
                        await db_session.commit()
                        success += 1
                        # Skip trying issn2 if we already got fees from fix_issn
                        continue
                        
                except httpx.TimeoutException:
                    print(f"Timeout exception for ISSN: {fix_issn}")
                    errors += 1
                except Exception as e:
                    print(f"Error processing ISSN {fix_issn}: {str(e)}")
                    errors += 1
                    await db_session.rollback()
            
            # Try with secondary ISSN if primary failed or doesn't exist
            if issn2:
                try:
                    # Scrape fees from DOAJ
                    fees = await scrape_doaj_fees(issn2)
                    
                    if fees['raw'] or fees['license']:
                        # Handle "no publication fees" case
                        if fees['raw'] and "no publication fees" in fees['raw'].lower():
                            fees['USD'] = 0
                            fees['EUR'] = 0
                            fees['GBP'] = 0
                            fees['raw'] = "No charge"
                        
                        # Check if record already exists in JOMetaAPCModel
                        existing = await db_session.execute(
                            select(JOMetaAPCModel)
                            .where(JOMetaAPCModel.issn == issn2)
                        )
                        existing_record = existing.scalar_one_or_none()
                        
                        if existing_record:
                            # Update existing record
                            await db_session.execute(
                                update(JOMetaAPCModel)
                                .where(JOMetaAPCModel.issn == issn2)
                                .values(
                                    fee_usd=fees['USD'],
                                    fee_eur=fees['EUR'],
                                    fee_gbp=fees['GBP'],
                                    apc=fees['raw'],
                                    license=fees['license']
                                )
                            )
                        else:
                            # Create new record
                            new_record = JOMetaAPCModel(
                                issn=issn2,
                                fee_usd=fees['USD'],
                                fee_eur=fees['EUR'],
                                fee_gbp=fees['GBP'],
                                apc=fees['raw'],
                                license=fees['license']
                            )
                            db_session.add(new_record)
                        
                        await db_session.commit()
                        success += 1
                        
                except httpx.TimeoutException:
                    print(f"Timeout exception for ISSN2: {issn2}")
                    errors += 1
                except Exception as e:
                    print(f"Error processing ISSN2 {issn2}: {str(e)}")
                    errors += 1
                    await db_session.rollback()
    
    print(f"Completed processing {total} journal records")
    print(f"Success: {success}, Errors: {errors}")
    
    return {
        "message": "Fee scraping completed",
        "total": total,
        "success": success,
        "errors": errors
    }


@router.post('/upload_excel_fee', tags=["External Link"])
async def upload_excel_fee(
    file: UploadFile = File(...),
    db_session: AsyncSession = Depends(get_async_db)
):
    try:
        results = await db_session.execute(
            select(
                JOMetaExternalLinkModel.issn,
                JOMetaExternalLinkModel.id
            )
            .distinct()
            .order_by(JOMetaExternalLinkModel.id.asc())
        )
        issns = [row[0] for row in results.fetchall()]

        processed_issns = ['-'.join([issn[:4], issn[4:]]) for issn in issns]

        if not file.filename.endswith((".xlsx", "xls", "csv")):
            raise HTTPException(
                status_code=400,
                detail="Only Excel files (.xlsx) are allowed."
            )
        try:
            with NamedTemporaryFile(delete=False) as temp_file:
                temp_file.write(await file.read())
                temp_file.seek(0)
                df = pd.read_excel(temp_file)
        except Exception as e:
            print("An error occurred:", e)
            raise HTTPException(
                status_code=500,
                detail="An error occurred while saving or reading the file. "
                       "Please check the file or close the file in use."
            )
        need_data = df[['eISSN', 'USD \'23']]

        for _, row in need_data.iterrows():
            eissn = row['eISSN']

            if eissn in processed_issns:
                usd_value = row["USD '23"]
                if not pd.isnull(usd_value):
                    doaj_fee = f"{usd_value} USD"
                    print(1111111111111111)

                    fix_eissn = ''.join(eissn.split('-'))
                    await db_session.execute(
                        update(JOAllExcelDataModel)
                        .where(and_(
                            JOAllExcelDataModel.fix_issn == fix_eissn,
                            or_(
                                JOAllExcelDataModel.doaj_fee == None,
                                JOAllExcelDataModel.doaj_fee == '',
                                JOAllExcelDataModel.doaj_fee == 'null',
                                JOAllExcelDataModel.doaj_fee == 'no publication fees'
                            )
                        ))
                        .values(doaj_fee=doaj_fee)
                    )
                    await db_session.commit()

        return {"message": "Excel data processed successfully."}
    except Exception as e:
        return {"error": str(e)}


@router.post('/upload_springer_excel_fee', tags=["External Link"])
async def upload_springer_excel_fee(
    file: UploadFile = File(...),
    db_session: AsyncSession = Depends(get_async_db)
):
    try:
        results = await db_session.execute(
            select(
                JOMetaExternalLinkModel.issn,
                JOMetaExternalLinkModel.id
            )
            .distinct()
            .order_by(JOMetaExternalLinkModel.id.asc())
        )
        issns = [row[0] for row in results.fetchall()]

        processed_issns = ['-'.join([issn[:4], issn[4:]]) for issn in issns]

        if not file.filename.endswith((".xlsx", "xls", "csv")):
            raise HTTPException(
                status_code=400,
                detail="Only Excel files (.xlsx) are allowed."
            )
        try:
            with NamedTemporaryFile(delete=False) as temp_file:
                temp_file.write(await file.read())
                temp_file.seek(0)
                df = pd.read_excel(temp_file)
        except Exception as e:
            print("An error occurred:", e)
            raise HTTPException(
                status_code=500,
                detail="An error occurred while saving or reading the file. "
                       "Please check the file or close the file in use."
            )
        need_data = df[['eISSN', 'USD \'24', 'EUR \'24', 'GBP \'24', 'Default License']]

        for _, row in need_data.iterrows():
            eissn = row['eISSN']

            eissn_str = str(eissn)
            fix_eissn = ''.join(eissn_str.split('-'))
            if eissn in processed_issns:
                license_value = row["Default License"]
                usd_value = row["USD '24"]
                eur_value = row["EUR '24"]
                gbp_value = row["GBP '24"]

                existing_entry = await db_session.execute(
                    select(JOSpringerExcelDataModel).where(
                        JOSpringerExcelDataModel.issn == fix_eissn
                    )
                )

                if existing_entry.scalar():
                    await db_session.execute(
                        update(JOSpringerExcelDataModel)
                        .where(JOSpringerExcelDataModel.issn == fix_eissn)
                        .values(
                            license=license_value,
                            fee_usd=str(usd_value),
                            fee_eur=str(eur_value),
                            fee_gbp=str(gbp_value)
                        )
                    )
                else:
                    await db_session.execute(
                        insert(JOSpringerExcelDataModel)
                        .values(
                            issn=fix_eissn,
                            license=license_value,
                            fee_usd=str(usd_value),
                            fee_eur=str(eur_value),
                            fee_gbp=str(gbp_value)
                        )
                    )

                await db_session.commit()

        return {"message": "Excel data processed successfully."}
    except Exception as e:
        return {"error": str(e)}

@router.get('/scrape_sjr_info', tags=["External Link"])
async def scrape_sjr_info(db_session: AsyncSession = Depends(get_async_db)):
    results = await db_session.execute(
        select(JOMetaExternalLinkModel.id, JOMetaExternalLinkModel.sourceid)
        # Remove the where condition to select all records
    )
    records = results.fetchall()

    async with httpx.AsyncClient(timeout=httpx.Timeout(30.0)) as client:
        for record in records:
            id, sourceid = record
            sjr_link = f"https://www.scimagojr.com/journalsearch.php?q={sourceid}&tip=sid&clean=0"
            
            try:
                response = await client.get(sjr_link)
                if response.status_code == 200:
                    soup = BeautifulSoup(response.content, 'html.parser')
                    embed_div = soup.find('div', class_='widgetlegend')
                    fullwidth_div = soup.find('div', class_='fullwidth')
                    
                    embed_sjr = None
                    scope = None
                    
                    if embed_div:
                        embed_input = embed_div.find('input', id='embed_code')
                        if embed_input:
                            embed_sjr = embed_input['value']
                        else:
                            print(f"Embed code not found for sourceid: {sourceid}")
                    
                    if fullwidth_div:
                        scope_h2 = fullwidth_div.find('h2', string='Scope')
                        if scope_h2:
                            scope = scope_h2.find_next_sibling(text=True).strip()
                        else:
                            print(f"Scope section not found for sourceid: {sourceid}")
                    
                    await db_session.execute(
                        update(JOMetaExternalLinkModel)
                        .where(JOMetaExternalLinkModel.id == id)
                        .values(sjr_link=sjr_link, embed_sjr=embed_sjr, scope=scope)
                    )
                    await db_session.commit()
                else:
                    print(f"Failed to fetch SJR page for sourceid: {sourceid}")
            except httpx.TimeoutException:
                print(f"Timeout error occurred for sourceid: {sourceid}")
            except Exception as e:
                print(f"An error occurred for sourceid {sourceid}: {str(e)}")

    return {"message": "SJR info scraping completed"}
    
    
@router.post("/clean_external_links", tags=["External Link"])
async def clean_external_links(
    db_session: AsyncSession = Depends(get_async_db)
):
    try:
        print("Starting cleanup process...")
        
        # 1. 從 all_excel_data 獲取所有有效的 ISSN
        print("Collecting valid ISSNs...")
        excel_data_query = select(
            JOAllExcelDataModel.issn,
            JOAllExcelDataModel.issn2
        ).where(
            or_(
                JOAllExcelDataModel.issn.isnot(None),
                JOAllExcelDataModel.issn2.isnot(None)
            )
        )
        result = await db_session.execute(excel_data_query)
        records = result.fetchall()
        
        valid_issns = set()
        total = len(records)
        for i, row in enumerate(records, 1):
            if i % 1000 == 0:  # 每處理1000筆顯示一次進度
                print(f"Processing ISSNs: {i}/{total}")
            
            issn, issn2 = row
            if issn:
                valid_issns.add(issn)
            if issn2:
                valid_issns.add(issn2)

        print(f"Found {len(valid_issns)} valid unique ISSNs")

        # 2. 使用臨時表來處理大量的 ISSN
        print("Creating temporary table...")
        await db_session.execute(text("""
            CREATE TEMP TABLE valid_issns (
                issn VARCHAR(255) PRIMARY KEY
            )
        """))

        # 分批插入有效的 ISSN
        print("Inserting valid ISSNs into temporary table...")
        batch_size = 1000
        issn_list = list(valid_issns)
        for i in range(0, len(issn_list), batch_size):
            batch = [{"issn": issn} for issn in issn_list[i:i+batch_size]]
            await db_session.execute(
                text("INSERT INTO valid_issns (issn) VALUES (:issn)"),
                batch
            )
            print(f"Inserted {min(i+batch_size, len(issn_list))}/{len(issn_list)} ISSNs")

        # 使用臨時表執行刪除操作
        print("Deleting invalid records...")
        delete_query = text("""
            DELETE FROM jo_meta_external_link
            WHERE issn NOT IN (SELECT issn FROM valid_issns)
            AND (issn2 IS NULL OR issn2 NOT IN (SELECT issn FROM valid_issns))
        """)
        result = await db_session.execute(delete_query)
        deleted_count = result.rowcount

        # 清理臨時表
        await db_session.execute(text("DROP TABLE valid_issns"))
        
        await db_session.commit()
        print("Cleanup completed!")
        
        return {
            "status": "success",
            "message": f"Successfully cleaned external links. Deleted {deleted_count} records.",
            "deleted_count": deleted_count,
            "total_processed": total,
            "valid_issns_count": len(valid_issns)
        }
        
    except Exception as e:
        await db_session.rollback()
        print(f"Error occurred: {str(e)}")
        return {
            "status": "error",
            "message": str(e)
        }
    
@router.get('/scrape_all_doaj_links', tags=["External Link"])
async def scrape_all_doaj_links(db_session: AsyncSession = Depends(get_async_db)):
    """
    Iterate through all records in JOAllExcelDataModel and scrape DOAJ links for each ISSN.
    Updates the external link table with the DOAJ links.
    """
    # Get all ISSNs from JOAllExcelDataModel
    results = await db_session.execute(
        select(
            JOAllExcelDataModel.fix_issn
        )
        .distinct()
        .where(JOAllExcelDataModel.fix_issn.isnot(None))
        .order_by(JOAllExcelDataModel.fix_issn.asc())
    )
    records = results.fetchall()
    
    total = len(records)
    processed = 0
    success = 0
    errors = 0
    
    print(f"Starting to process {total} ISSNs for DOAJ links...")

    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0)) as client:
        for record in records:
            issn = record[0]
            processed += 1
            
            if processed % 10 == 0:
                print(f"Progress: {processed}/{total} ISSNs processed")
            
            try:
                # Scrape DOAJ link
                doaj_link = await scrape_doaj_link(issn)
                
                if doaj_link:
                    # Check if record exists in external link table
                    existing = await db_session.execute(
                        select(JOMetaExternalLinkModel)
                        .where(JOMetaExternalLinkModel.issn == issn)
                    )
                    existing_record = existing.scalar_one_or_none()
                    
                    if existing_record:
                        # Update existing record
                        await db_session.execute(
                            update(JOMetaExternalLinkModel)
                            .where(JOMetaExternalLinkModel.issn == issn)
                            .values(doaj_link=doaj_link)
                        )
                    else:
                        # Create new record
                        new_record = JOMetaExternalLinkModel(
                            issn=issn,
                            doaj_link=doaj_link
                        )
                        db_session.add(new_record)
                    
                    await db_session.commit()
                    success += 1
                    
            except httpx.TimeoutException:
                print(f"Timeout exception for ISSN: {issn}")
                errors += 1
            except Exception as e:
                print(f"Error processing ISSN {issn}: {str(e)}")
                errors += 1
                await db_session.rollback()
    
    print(f"Completed processing {total} ISSNs")
    print(f"Success: {success}, Errors: {errors}")
    
    return {
        "message": "DOAJ link scraping completed",
        "total": total,
        "success": success,
        "errors": errors
    }
    
    
async def scrape_doaj_license(issn: str) -> Optional[str]:
    """
    Scrape only license information from DOAJ with extensive debugging
    """
    issn_with_hyphen = '-'.join([issn[:4], issn[4:]])
    url = f"https://doaj.org/toc/{issn_with_hyphen}"
    print(f"Scraping license from: {url}")
    
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0)) as client:
        try:
            response = await client.get(url)
            print(f"Response status: {response.status_code}")
            
            if response.status_code == 200:
                html_content = response.text
                print(f"HTML content length: {len(html_content)}")
                
                # 直接使用正則表達式在 HTML 中查找 license 信息
                import re
                
                # 查找 "This journal uses" 後面的 CC license
                print("Trying regex pattern 1...")
                pattern1 = r'This journal uses[^<>]*<strong>(CC[^<>]+)</strong>'
                match1 = re.search(pattern1, html_content, re.IGNORECASE)
                if match1:
                    license_text = match1.group(1).strip()
                    print(f"Found license with pattern 1: {license_text}")
                    return license_text
                
                # 查找任何 strong 標籤中的 CC license
                print("Trying regex pattern 2...")
                pattern2 = r'<strong>(CC BY[^<>]+)</strong>'
                match2 = re.search(pattern2, html_content, re.IGNORECASE)
                if match2:
                    license_text = match2.group(1).strip()
                    print(f"Found license with pattern 2: {license_text}")
                    return license_text
                
                # 使用 BeautifulSoup 進行更結構化的解析
                print("Using BeautifulSoup for parsing...")
                soup = BeautifulSoup(html_content, 'html.parser')
                
                # 查找所有 strong 標籤
                print("Looking for CC in strong tags...")
                for strong in soup.find_all('strong'):
                    if strong.text and ("CC BY" in strong.text or "CC-BY" in strong.text):
                        license_text = strong.text.strip()
                        print(f"Found license in strong tag: {license_text}")
                        return license_text
                
                # 查找包含 "license" 的段落
                print("Looking for paragraphs with 'license'...")
                for p in soup.find_all('p'):
                    if p.text and "license" in p.text.lower():
                        print(f"Found paragraph with 'license': {p.text[:100]}...")
                        strong_tags = p.find_all('strong')
                        for strong in strong_tags:
                            if strong.text and ("CC" in strong.text):
                                license_text = strong.text.strip()
                                print(f"Found license in paragraph: {license_text}")
                                return license_text
                
                # 查找 Best practice 部分
                print("Looking for 'Best practice' section...")
                best_practice = soup.find('h3', string=lambda s: s and "Best practice" in s)
                if best_practice:
                    print("Found 'Best practice' section")
                    # 查找 Best practice 後的文章
                    article = best_practice.find_next('article')
                    if article:
                        print(f"Found article after 'Best practice': {article.text[:100]}...")
                        # 查找文章中的所有段落
                        for p in article.find_all('p'):
                            print(f"Paragraph in article: {p.text[:100]}...")
                            if "license" in p.text.lower():
                                print(f"Found paragraph with 'license' in article: {p.text}")
                                # 查找段落中的 strong 標籤
                                strong_tags = p.find_all('strong')
                                for strong in strong_tags:
                                    print(f"Strong tag in license paragraph: {strong.text}")
                                    if "CC" in strong.text:
                                        license_text = strong.text.strip()
                                        print(f"Found license in article: {license_text}")
                                        return license_text
                
                # 如果以上方法都失敗，嘗試查找 Creative Commons 圖標
                print("Looking for Creative Commons icons...")
                cc_icons = soup.find_all(class_="cc-icon")
                if cc_icons:
                    print(f"Found {len(cc_icons)} CC icons")
                    # 查找圖標附近的 license 文本
                    for icon in cc_icons:
                        parent = icon.parent
                        while parent and parent.name != 'a':
                            parent = parent.parent
                        if parent and parent.name == 'a':
                            href = parent.get('href', '')
                            print(f"Found CC icon with href: {href}")
                            if 'creativecommons.org/licenses/' in href:
                                license_type = href.split('/licenses/')[1].split('/')[0]
                                license_text = f"CC {license_type.upper()}"
                                print(f"Extracted license from href: {license_text}")
                                return license_text
                
                print(f"No license found for ISSN: {issn}")
            else:
                print(f"Error: {response.status_code} for ISSN: {issn}")
                
        except httpx.TimeoutException:
            print(f"Timeout exception for ISSN: {issn}")
        except Exception as e:
            print(f"Error processing ISSN {issn}: {str(e)}")
            import traceback
            traceback.print_exc()
    
    return None


@router.get('/get_licenses_only', tags=["External Link"])
async def get_licenses_only(db_session: AsyncSession = Depends(get_async_db)):
    """
    Endpoint to scrape only license information from DOAJ and update the database
    """
    # Get all ISSNs from JOMetaAPCModel that have fees but no license
    results = await db_session.execute(
        select(
            JOMetaAPCModel.issn
        )
        .distinct()
        .where(
            and_(
                JOMetaAPCModel.apc.isnot(None),
                or_(
                    JOMetaAPCModel.license.is_(None),
                    JOMetaAPCModel.license == ""
                )
            )
        )
        .order_by(JOMetaAPCModel.issn.asc())
    )
    records = results.fetchall()
    
    total = len(records)
    processed = 0
    success = 0
    errors = 0
    
    print(f"Starting to process {total} journal records for license information...")

    for record in records:
        issn = record[0]
        processed += 1
        
        if processed % 10 == 0:
            print(f"Progress: {processed}/{total} records processed")
        
        try:
            # Scrape license from DOAJ
            license_text = await scrape_doaj_license(issn)
            
            if license_text:
                # Update the record with the license information
                await db_session.execute(
                    update(JOMetaAPCModel)
                    .where(JOMetaAPCModel.issn == issn)
                    .values(license=license_text)
                )
                
                await db_session.commit()
                success += 1
                
        except Exception as e:
            print(f"Error processing ISSN {issn}: {str(e)}")
            errors += 1
            await db_session.rollback()
    
    print(f"Completed processing {total} journal records")
    print(f"Success: {success}, Errors: {errors}")
    
    return {
        "message": "License scraping completed",
        "total": total,
        "success": success,
        "errors": errors
    }
    
    
@router.get('/test_license_scraper', tags=["External Link"])
async def test_license_scraper(
    issn: Optional[str] = None,
    limit: int = 5,
    db_session: AsyncSession = Depends(get_async_db)
):
    """
    Test the license scraper with a single ISSN or a small batch
    """
    results = []
    
    if issn:
        # Test with specific ISSN
        license_text = await scrape_doaj_license(issn)
        results.append({
            "issn": issn,
            "license": license_text,
            "success": license_text is not None
        })
    else:
        # Test with a small batch
        query = select(JOMetaAPCModel.issn).distinct().limit(limit)
        records = await db_session.execute(query)
        
        for record in records.fetchall():
            test_issn = record[0]
            license_text = await scrape_doaj_license(test_issn)
            results.append({
                "issn": test_issn,
                "license": license_text,
                "success": license_text is not None
            })
    
    return {
        "message": "License scraper test completed",
        "results": results
    }
    
    
@router.get('/scrape_sjr_additional_links', tags=["External Link"])
async def scrape_sjr_additional_links(
    limit: Optional[int] = None,
    db_session: AsyncSession = Depends(get_async_db)
):
    """
    爬取 ScimagoJR 網站上的額外連結
    - 期刊主頁 URL
    - 如何在此期刊發表論文的 URL
    
    注意：此操作直接在請求中執行，而不是後台任務，以避免異步問題
    """
    try:
        # 獲取所有需要更新的帶有 sourceid 的外部連結
        query = select(
            JOMetaExternalLinkModel.id,
            JOMetaExternalLinkModel.sourceid
        ).where(
            JOMetaExternalLinkModel.sourceid.isnot(None)
        )
        
        if limit:
            query = query.limit(limit)
            
        result = await db_session.execute(query)
        # 只獲取 ID 和 sourceid，避免延遲加載問題
        external_links = result.all()
        
        logging.info(f"找到 {len(external_links)} 個帶有 sourceid 的期刊")
        
        updated_count = 0
        processed_count = 0
        
        # 一次處理一個期刊
        for link_id, sourceid in external_links:
            processed_count += 1
            
            # 每次處理 10 條記錄提交一次，以減少資料庫壓力
            if processed_count % 10 == 0:
                await db_session.commit()
                logging.info(f"已處理 {processed_count}/{len(external_links)} 個期刊，成功更新 {updated_count} 個")
            
            # 檢查是否有有效的源ID
            if not sourceid:
                continue
                
            try:
                # 構建SJR URL
                url = f"https://www.scimagojr.com/journalsearch.php?q={sourceid}&tip=sid&clean=0"
                
                # 請求頁面
                async with httpx.AsyncClient(timeout=30) as client:
                    response = await client.get(url)
                    
                    if response.status_code != 200:
                        logging.warning(f"無法獲取 sourceid 為 {sourceid} 的 SJR 頁面: {response.status_code}")
                        continue
                    
                    # 解析HTML
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # 初始化更新標誌
                    has_updates = False
                    
                    # 找到主頁鏈接
                    homepage_link = soup.find('a', id='question_journal', string='Homepage')
                    homepage_url = homepage_link['href'] if homepage_link and homepage_link.has_attr('href') else None
                    
                    # 找到發布鏈接
                    publish_link = soup.find('a', id='question_journal', string='How to publish in this journal')
                    publish_url = publish_link['href'] if publish_link and publish_link.has_attr('href') else None
                    
                    # 檢查是否找到了至少一個鏈接
                    if homepage_url or publish_url:
                        # 直接使用 UPDATE 語句更新記錄，避免 ORM 延遲加載問題
                        update_values = {}
                        
                        if homepage_url:
                            update_values["sjr_homepage"] = homepage_url
                            has_updates = True
                            
                        if publish_url:
                            update_values["sjr_how_to_publish_in_this_journal"] = publish_url
                            has_updates = True
                        
                        if has_updates:
                            from sqlalchemy import update
                            update_stmt = update(JOMetaExternalLinkModel).where(
                                JOMetaExternalLinkModel.id == link_id
                            ).values(**update_values)
                            
                            await db_session.execute(update_stmt)
                            updated_count += 1
                            logging.info(f"已更新 sourceid 為 {sourceid} 的鏈接")
                
                # 短暫延遲以尊重服務器
                await asyncio.sleep(1)
                
            except Exception as inner_e:
                logging.exception(f"處理 sourceid 為 {sourceid} 時出錯: {str(inner_e)}")
                continue
        
        # 最後提交所有更改
        await db_session.commit()
        
        logging.info(f"完成爬取。總共處理: {len(external_links)}，成功更新: {updated_count}")
        return {
            "status": "success",
            "message": f"完成處理 {len(external_links)} 個期刊，成功更新 {updated_count} 個"
        }
            
    except Exception as e:
        logging.exception(f"處理 SJR 額外連結時出錯: {str(e)}")
        await db_session.rollback()
        return {
            "status": "error",
            "message": f"處理過程中出錯: {str(e)}"
        }
    
    
@router.get('/scrape_sjr_email', tags=["External Link"])
async def scrape_sjr_email(
    limit: Optional[int] = None,
    db_session: AsyncSession = Depends(get_async_db)
):
    """
    爬取 ScimagoJR 網站上的期刊 email 資訊
    
    Args:
        limit: 限制處理的記錄數量，用於測試
        db_session: 資料庫會話
        
    Returns:
        處理結果的摘要
    """
    try:
        # 獲取所有需要更新的帶有 sourceid 的外部連結
        query = select(
            JOMetaExternalLinkModel.id,
            JOMetaExternalLinkModel.sourceid
        ).where(
            JOMetaExternalLinkModel.sourceid.isnot(None)
        )
        
        if limit:
            query = query.limit(limit)
            
        result = await db_session.execute(query)
        external_links = result.all()
        
        logging.info(f"找到 {len(external_links)} 個帶有 sourceid 的期刊")
        
        updated_count = 0
        processed_count = 0
        
        # 一次處理一個期刊
        for link_id, sourceid in external_links:
            processed_count += 1
            
            # 每次處理 10 條記錄提交一次，以減少資料庫壓力
            if processed_count % 10 == 0:
                await db_session.commit()
                logging.info(f"已處理 {processed_count}/{len(external_links)} 個期刊，成功更新 {updated_count} 個")
            
            # 檢查是否有有效的源ID
            if not sourceid:
                continue
                
            try:
                # 構建SJR URL
                url = f"https://www.scimagojr.com/journalsearch.php?q={sourceid}&tip=sid&clean=0"
                
                # 請求頁面
                async with httpx.AsyncClient(timeout=30) as client:
                    response = await client.get(url)
                    
                    if response.status_code != 200:
                        logging.warning(f"無法獲取 sourceid 為 {sourceid} 的 SJR 頁面: {response.status_code}")
                        continue
                    
                    # 解析HTML
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # 查找含有 email 的鏈接 (格式: <a href="mailto:xxx@xxx.xxx" target="_blank" id="question_journal">xxx@xxx.xxx</a>)
                    email_link = soup.find('a', id='question_journal', href=lambda href: href and href.startswith('mailto:'))
                    
                    if email_link:
                        # 從郵件鏈接中提取郵件地址
                        email = email_link.text.strip()
                        
                        # 如果郵件地址有效，更新資料庫
                        if '@' in email:
                            # 直接使用 UPDATE 語句更新記錄
                            update_stmt = update(JOMetaExternalLinkModel).where(
                                JOMetaExternalLinkModel.id == link_id
                            ).values(email=email)
                            
                            await db_session.execute(update_stmt)
                            updated_count += 1
                            logging.info(f"已更新 sourceid 為 {sourceid} 的期刊郵箱為: {email}")
                        else:
                            logging.warning(f"找到的郵箱格式不正確: {email}")
                    else:
                        logging.info(f"未找到 sourceid 為 {sourceid} 的郵箱信息")
                
                # 短暫延遲以尊重服務器
                await asyncio.sleep(1)
                
            except Exception as inner_e:
                logging.exception(f"處理 sourceid 為 {sourceid} 時出錯: {str(inner_e)}")
                continue
        
        # 最後提交所有更改
        await db_session.commit()
        
        logging.info(f"完成爬取郵箱。總共處理: {len(external_links)}，成功更新: {updated_count}")
        return {
            "status": "success",
            "message": f"完成處理 {len(external_links)} 個期刊，成功更新 {updated_count} 個郵箱",
            "processed": len(external_links),
            "updated": updated_count
        }
            
    except Exception as e:
        logging.exception(f"處理 SJR 郵箱時出錯: {str(e)}")
        await db_session.rollback()
        return {
            "status": "error",
            "message": f"處理過程中出錯: {str(e)}"
        }


# 增加一個批次處理端點，用於同時爬取所有SJR相關信息（主頁、發表指南、郵箱）
@router.get('/scrape_sjr_all_info', tags=["External Link"])
async def scrape_sjr_all_info(
    limit: Optional[int] = None,
    db_session: AsyncSession = Depends(get_async_db)
):
    """
    一次性爬取 ScimagoJR 網站上的所有期刊相關信息（主頁、發表指南、郵箱）
    
    Args:
        limit: 限制處理的記錄數量，用於測試
        db_session: 資料庫會話
        
    Returns:
        處理結果的摘要
    """
    try:
        # 獲取所有需要更新的帶有 sourceid 的外部連結
        query = select(
            JOMetaExternalLinkModel.id,
            JOMetaExternalLinkModel.sourceid
        ).where(
            JOMetaExternalLinkModel.sourceid.isnot(None)
        )
        
        if limit:
            query = query.limit(limit)
            
        result = await db_session.execute(query)
        external_links = result.all()
        
        logging.info(f"找到 {len(external_links)} 個帶有 sourceid 的期刊")
        
        updated_count = 0
        processed_count = 0
        
        # 一次處理一個期刊
        for link_id, sourceid in external_links:
            processed_count += 1
            
            # 每次處理 10 條記錄提交一次，以減少資料庫壓力
            if processed_count % 10 == 0:
                await db_session.commit()
                logging.info(f"已處理 {processed_count}/{len(external_links)} 個期刊，成功更新 {updated_count} 個")
            
            # 檢查是否有有效的源ID
            if not sourceid:
                continue
                
            try:
                # 構建SJR URL
                url = f"https://www.scimagojr.com/journalsearch.php?q={sourceid}&tip=sid&clean=0"
                
                # 請求頁面
                async with httpx.AsyncClient(timeout=30) as client:
                    response = await client.get(url)
                    
                    if response.status_code != 200:
                        logging.warning(f"無法獲取 sourceid 為 {sourceid} 的 SJR 頁面: {response.status_code}")
                        continue
                    
                    # 解析HTML
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # 初始化更新標誌和更新值
                    has_updates = False
                    update_values = {}
                    
                    # 找到主頁鏈接
                    homepage_link = soup.find('a', id='question_journal', string='Homepage')
                    homepage_url = homepage_link['href'] if homepage_link and homepage_link.has_attr('href') else None
                    
                    # 找到發布鏈接
                    publish_link = soup.find('a', id='question_journal', string='How to publish in this journal')
                    publish_url = publish_link['href'] if publish_link and publish_link.has_attr('href') else None
                    
                    # 找到郵箱鏈接
                    email_link = soup.find('a', id='question_journal', href=lambda href: href and href.startswith('mailto:'))
                    email = email_link.text.strip() if email_link else None
                    
                    # 更新值
                    if homepage_url:
                        update_values["sjr_homepage"] = homepage_url
                        has_updates = True
                        
                    if publish_url:
                        update_values["sjr_how_to_publish_in_this_journal"] = publish_url
                        has_updates = True
                        
                    if email and '@' in email:
                        update_values["email"] = email
                        has_updates = True
                    
                    # 找到嵌入代碼
                    embed_div = soup.find('div', class_='widgetlegend')
                    if embed_div:
                        embed_input = embed_div.find('input', id='embed_code')
                        if embed_input and embed_input.has_attr('value'):
                            embed_sjr = embed_input['value']
                            update_values["embed_sjr"] = embed_sjr
                            has_updates = True
                    
                    # 找到範圍
                    fullwidth_div = soup.find('div', class_='fullwidth')
                    if fullwidth_div:
                        scope_h2 = fullwidth_div.find('h2', string='Scope')
                        if scope_h2:
                            scope = scope_h2.find_next_sibling(text=True)
                            if scope:
                                scope = scope.strip()
                                update_values["scope"] = scope
                                has_updates = True
                    
                    if has_updates:
                        # 更新資料庫
                        update_stmt = update(JOMetaExternalLinkModel).where(
                            JOMetaExternalLinkModel.id == link_id
                        ).values(**update_values)
                        
                        await db_session.execute(update_stmt)
                        await db_session.commit()
                        updated_count += 1
                        
                        # 記錄更新內容
                        update_details = []
                        if "sjr_homepage" in update_values:
                            update_details.append("主頁")
                        if "sjr_how_to_publish_in_this_journal" in update_values:
                            update_details.append("發表指南")
                        if "email" in update_values:
                            update_details.append("郵箱")
                        if "embed_sjr" in update_values:
                            update_details.append("嵌入代碼")
                        if "scope" in update_values:
                            update_details.append("範圍")
                            
                        logging.info(f"已更新 sourceid 為 {sourceid} 的期刊信息: {', '.join(update_details)}")
                
                # 短暫延遲以尊重服務器
                await asyncio.sleep(1)
                
            except Exception as inner_e:
                logging.exception(f"處理 sourceid 為 {sourceid} 時出錯: {str(inner_e)}")
                continue
        
        # 最後提交所有更改
        await db_session.commit()
        
        logging.info(f"完成爬取所有信息。總共處理: {len(external_links)}，成功更新: {updated_count}")
        return {
            "status": "success",
            "message": f"完成處理 {len(external_links)} 個期刊，成功更新 {updated_count} 個",
            "processed": len(external_links),
            "updated": updated_count
        }
            
    except Exception as e:
        logging.exception(f"處理 SJR 信息時出錯: {str(e)}")
        await db_session.rollback()
        return {
            "status": "error",
            "message": f"處理過程中出錯: {str(e)}"
        }
    
    
@router.get('/get_journal_emails', tags=["External Link"])
async def get_journal_emails(db_session: AsyncSession = Depends(get_async_db)):
    """
    查詢所有期刊的email與對應title
    通過issn或issn2關聯jo_meta_external_link和jo_meta_all_excel_data表
    
    返回:
        期刊email和title的列表
    """
    try:
        # 使用SQL查詢關聯兩個表格
        query = text("""
            SELECT 
                e.email, 
                a.title,
                e.issn,
                a.publisher,
                a.jo_type
            FROM 
                jo_meta_external_link e
            LEFT JOIN 
                jo_meta_all_excel_data a
            ON 
                (e.issn = a.fix_issn OR e.issn = a.issn2 OR e.issn2 = a.fix_issn)
            WHERE 
                e.email IS NOT NULL
            ORDER BY 
                a.title
        """)
        
        result = await db_session.execute(query)
        records = result.fetchall()
        
        # 轉換為字典列表
        journals = []
        for record in records:
            journals.append({
                "email": record[0],
                "title": record[1],
                "issn": record[2],
                "publisher": record[3],
                "type": record[4]
            })
        
        return {
            "count": len(journals),
            "journals": journals
        }
    
    except Exception as e:
        logging.exception(f"獲取期刊email時出錯: {str(e)}")
        return {
            "status": "error",
            "message": f"處理過程中出錯: {str(e)}"
        }
    
    
@router.get('/get_journal_emails_with_fixed_encoding', tags=["External Link"])
async def get_journal_emails_with_fixed_encoding(db_session: AsyncSession = Depends(get_async_db)):
    """
    查詢所有期刊的email與對應title，並修復編碼問題
    通過issn或issn2關聯jo_meta_external_link和jo_meta_all_excel_data表
    
    返回:
        期刊email和修復編碼後的title列表
    """
    try:
        # 使用SQL查詢關聯兩個表格
        query = text("""
            SELECT 
                e.email, 
                a.title,
                e.issn,
                a.publisher,
                a.jo_type
            FROM 
                jo_meta_external_link e
            LEFT JOIN 
                jo_meta_all_excel_data a
            ON 
                (LPAD(e.issn, 8, '0') = a.fix_issn OR 
                 LPAD(e.issn, 8, '0') = a.issn2 OR 
                 LPAD(e.issn2, 8, '0') = a.fix_issn)
            WHERE 
                e.email IS NOT NULL
            ORDER BY 
                a.title;
        """)
        
        result = await db_session.execute(query)
        records = result.fetchall()
        
        # 定義編碼修復函數，從get_all_excel_data.py借用邏輯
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
            except Exception:
                pass
                
            # 方法3: 特定編碼轉換 - Windows-1252 to UTF-8
            try:
                win_fixed = text.encode('cp1252').decode('utf-8')
                if '' not in win_fixed and win_fixed != text:
                    return win_fixed
            except Exception:
                pass
                
            # 方法4: 特定編碼轉換 - CP437 to UTF-8
            try:
                cp437_fixed = text.encode('cp437').decode('utf-8')
                if '' not in cp437_fixed and cp437_fixed != text:
                    return cp437_fixed
            except Exception:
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
                '├░': 'ı',
                '┬░': '°'
            }
            
            result = text
            for error, correct in known_errors.items():
                result = result.replace(error, correct)
                
            if result != text:
                return result
                
            # 如果上述方法都無效，返回原始文本
            return text
        
        # 處理結果，修復亂碼
        journals = []
        fixed_count = 0
        for record in records:
            title = record[1] if record[1] else ""
            publisher = record[3] if record[3] else ""
            
            # 修復title編碼
            fixed_title = fix_encoding_text(title)
            fixed_publisher = fix_encoding_text(publisher)
            
            # 檢查是否有修復
            was_fixed = (fixed_title != title) or (fixed_publisher != publisher)
            if was_fixed:
                fixed_count += 1
            
            journals.append({
                "email": record[0],
                "title": {
                    "original": title,
                    "fixed": fixed_title,
                    "was_fixed": fixed_title != title
                },
                "issn": record[2],
                "publisher": {
                    "original": publisher,
                    "fixed": fixed_publisher,
                    "was_fixed": fixed_publisher != publisher
                },
                "type": record[4]
            })
        
        return {
            "count": len(journals),
            "fixed_count": fixed_count,
            "journals": journals
        }
    
    except Exception as e:
        logging.exception(f"獲取期刊email時出錯: {str(e)}")
        return {
            "status": "error",
            "message": f"處理過程中出錯: {str(e)}"
        }
    
    
@router.get('/download_journal_emails_excel', tags=["External Link"])
async def download_journal_emails_excel(db_session: AsyncSession = Depends(get_async_db)):
    """
    將所有期刊的email和對應title下載為Excel檔案
    通過issn或issn2關聯jo_meta_external_link和jo_meta_all_excel_data表
    
    返回:
        Excel檔案下載
    """
    try:
        # 使用SQL查詢關聯兩個表格
        query = text("""
            SELECT 
                e.email, 
                a.title,
                e.issn,
                a.publisher,
                a.jo_type
            FROM 
                jo_meta_external_link e
            LEFT JOIN 
                jo_meta_all_excel_data a
            ON 
                (LPAD(e.issn, 8, '0') = a.fix_issn OR 
                 LPAD(e.issn, 8, '0') = a.issn2 OR 
                 LPAD(e.issn2, 8, '0') = a.fix_issn)
            WHERE 
                e.email IS NOT NULL
            ORDER BY 
                a.title;
        """)
        
        result = await db_session.execute(query)
        records = result.fetchall()
        
        # 定義編碼修復函數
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
            except Exception:
                pass
                
            # 方法3: 特定編碼轉換 - Windows-1252 to UTF-8
            try:
                win_fixed = text.encode('cp1252').decode('utf-8')
                if '' not in win_fixed and win_fixed != text:
                    return win_fixed
            except Exception:
                pass
                
            # 方法4: 特定編碼轉換 - CP437 to UTF-8
            try:
                cp437_fixed = text.encode('cp437').decode('utf-8')
                if '' not in cp437_fixed and cp437_fixed != text:
                    return cp437_fixed
            except Exception:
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
                '├░': 'ı',
                '┬░': '°'
            }
            
            result = text
            for error, correct in known_errors.items():
                result = result.replace(error, correct)
                
            if result != text:
                return result
                
            # 如果上述方法都無效，返回原始文本
            return text
        
        # 準備Excel數據
        journal_data = []
        for record in records:
            email = record[0] if record[0] else ""
            title = record[1] if record[1] else ""
            issn = record[2] if record[2] else ""
            publisher = record[3] if record[3] else ""
            jo_type = record[4] if record[4] else ""
            
            # 修復標題與出版商編碼
            fixed_title = fix_encoding_text(title)
            fixed_publisher = fix_encoding_text(publisher)
            
            # 添加到數據列表
            journal_data.append({
                "Email": email,
                "Title": fixed_title,
                "ISSN": issn,
                "Publisher": fixed_publisher,
                "Type": jo_type
            })
        
        # 創建DataFrame
        df = pd.DataFrame(journal_data)
        
        # 創建一個BytesIO對象作為Excel文件的緩衝區
        output = io.BytesIO()
        
        # 將DataFrame寫入Excel
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            df.to_excel(writer, sheet_name='Journal Emails', index=False)
            
            # 調整列寬度自適應
            worksheet = writer.sheets['Journal Emails']
            for idx, col in enumerate(df.columns):
                max_len = max(df[col].astype(str).apply(len).max(), len(col)) + 2
                worksheet.set_column(idx, idx, max_len)
        
        # 重置文件指針到開頭
        output.seek(0)
        
        # 返回Excel文件作為下載
        return StreamingResponse(
            output, 
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": "attachment; filename=journal_emails.xlsx"}
        )
    
    except Exception as e:
        logging.exception(f"生成Excel檔案時出錯: {str(e)}")
        return {
            "status": "error",
            "message": f"處理過程中出錯: {str(e)}"
        }
    
    
@router.post('/fix_database_encoding', tags=["External Link"])
async def fix_database_encoding(db_session: AsyncSession = Depends(get_async_db)):
    """
    直接修復資料庫中jo_meta_all_excel_data表的亂碼問題
    修復後資料將永久保存在資料庫，不需要每次都重新修復
    
    返回:
        修復的記錄數量和詳細信息
    """
    try:
        # 獲取所有可能包含亂碼的記錄
        query = select(JOAllExcelDataModel)
        result = await db_session.execute(query)
        all_records = result.scalars().all()
        
        if not all_records:
            return {
                "status": "info",
                "message": "資料庫中沒有記錄"
            }
        
        # 記錄修正的資料
        fixed_count = 0
        fixed_items = []
        
        # 定義編碼修復函數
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
            except Exception:
                pass
                
            # 方法3: 特定編碼轉換 - Windows-1252 to UTF-8
            try:
                win_fixed = text.encode('cp1252').decode('utf-8')
                if '' not in win_fixed and win_fixed != text:
                    return win_fixed
            except Exception:
                pass
                
            # 方法4: 特定編碼轉換 - CP437 to UTF-8
            try:
                cp437_fixed = text.encode('cp437').decode('utf-8')
                if '' not in cp437_fixed and cp437_fixed != text:
                    return cp437_fixed
            except Exception:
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
                '├░': 'ı',
                '┬░': '°',
                '├®': '®',
                '├â': 'â',
                '├í': 'í',
                '├û': 'û',
                '├ü': 'ü',
                '├æ': 'æ',
                '├Â': 'Â'
            }
            
            result = text
            for error, correct in known_errors.items():
                result = result.replace(error, correct)
                
            if result != text:
                return result
                
            # 如果上述方法都無效，返回原始文本
            return text
        
        # 每500筆提交一次，減輕資料庫負擔
        batch_size = 500
        processed_count = 0
        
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
            
            processed_count += 1
            
            # 每處理batch_size條記錄提交一次事務
            if processed_count % batch_size == 0:
                logging.info(f"已處理 {processed_count}/{len(all_records)} 筆記錄")
                await db_session.commit()
            
            if record_fixed:
                fixed_count += 1
                fixed_items.append({
                    'id': record.id,
                    'issn': record.fix_issn,
                    'changes': changes
                })
        
        # 最後一次提交
        await db_session.commit()
        
        # 回傳結果
        return {
            "status": "success",
            "message": f"成功修復 {fixed_count} 筆記錄中的亂碼",
            "total_checked": len(all_records),
            "fixed_count": fixed_count,
            "first_10_fixed_items": fixed_items[:10] if fixed_items else []  # 只返回前10個修復的項目，避免回應太大
        }
    
    except Exception as e:
        # 發生錯誤時回滾
        await db_session.rollback()
        logging.exception(f"修正資料庫亂碼時出錯: {str(e)}")
        return {
            "status": "error",
            "message": f"處理過程中出錯: {str(e)}"
        }
    
    