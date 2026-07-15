from fastapi import APIRouter, Depends, HTTPException, status,UploadFile, File
import pandas as pd
from db import get_async_db
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from models.jo_warning_journal import JOMetaWarniongJournalModel
from tempfile import NamedTemporaryFile
import os
import requests
from sqlalchemy import update, and_, or_,insert
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from typing import Optional
import httpx
from httpx import ConnectTimeout
from httpx import TimeoutException
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By

router = APIRouter()


# 這個網頁要用動態擷取的方式 所以要用selenium
@router.get('/scrape_early_warning_journals', tags=["Warning Journal"])
async def scrape_early_warning_journals(db_session: AsyncSession = Depends(get_async_db)):
    url = "https://earlywarning.fenqubiao.com/#/en/"

    # 使用Selenium打开页面
    options = Options()
    options.add_argument("--headless")  # 无头模式，不显示浏览器窗口
    driver = webdriver.Chrome(options=options)  # 需要安装Chrome浏览器和Chrome驱动
    driver.get(url)

    # 获取页面内容
    page_source = driver.page_source

    # 使用BeautifulSoup解析内容
    soup = BeautifulSoup(page_source, "html.parser")
    journals = []

    journal_list = soup.find("article", id="main")

    if journal_list:

        links = journal_list.find_all("a")
        for link in links:
            if "early-warning-journal-list" in link.get("href"):
                release_year = link.text.split()[-1]
                journal_url = f"{url}{link.get('href').replace('#/en/', '')}"

                journal_data_list  = await scrape_journal_data(journal_url)
                if journal_data_list:
                    for journal_data in journal_data_list:
                        journals.append(
                            {
                                "release_year": release_year,
                                "field_or_type": journal_data.get("field_or_type"),
                                "jcr_title": journal_data.get("jcr_title"),
                                "warning_level": journal_data.get("warning_level"),
                                "issn": journal_data.get("issn"),
                                "by_source": journal_url,
                            }
                        )

    # 检查并保存到数据库
    for journal in journals:
        existing_journal = await db_session.execute(
            select(JOMetaWarniongJournalModel).filter_by(
                release_year=journal.get("release_year"),
                jcr_title=journal.get("jcr_title"),
                by_source=journal.get("by_source"),
            )
        )
        if not existing_journal.scalar():
            db_journal = JOMetaWarniongJournalModel(
                release_year=journal.get("release_year"),
                field_or_type=journal.get("field_or_type"),
                jcr_title=journal.get("jcr_title"),
                warning_level=journal.get("warning_level"),
                issn=journal.get("issn"),
                by_source=journal.get("by_source"),
            )
            db_session.add(db_journal)

    await db_session.commit()

    # 关闭浏览器
    driver.quit()

    return journals

async def scrape_journal_data(journal_url):
    print("Fetching data from:", journal_url)
    options = Options()
    options.add_argument("--headless")
    driver = webdriver.Chrome(options=options)
    driver.get(journal_url)
    
    # 等待表格元素出現，最多等待10秒
    try:
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.TAG_NAME, "table"))
        )
    except:
        print("Table not found within the timeout period.")
    
    page_source = driver.page_source
    driver.quit()

    soup = BeautifulSoup(page_source, "html.parser")
    print("Page source length:", len(page_source))
    print("All tables found:", len(soup.find_all("table")))

    table = soup.find("table")
    if table:
        print("Table HTML:", table)
        rows = table.find_all("tr")
        data = []
        headers = [cell.text.strip() for cell in rows[0].find_all(["th", "td"])]
        
        is_2024_format = "ISSN/EISSN" in headers
        
        for row in rows[1:]:  # Skip the header row
            cells = row.find_all(["td", "th"])
            if cells:
                if is_2024_format:
                    if len(cells) >= 3:
                        jcr_title = cells[0].text.strip()
                        issn = cells[1].text.strip().replace("-", "")  # Remove hyphen
                        warning_reason = cells[2].text.strip()
                        data.append({
                            "jcr_title": jcr_title,
                            "issn": issn,
                            "warning_reason": warning_reason
                        })
                else:  # Pre-2024 format
                    if len(cells) == 3:
                        field_or_type = cells[0].text.strip()
                        jcr_title = cells[1].text.strip()
                        warning_level = cells[2].text.strip()
                        data.append({
                            "field_or_type": field_or_type,
                            "jcr_title": jcr_title,
                            "warning_level": warning_level
                        })

        if data:
            print("Data found:", data)
            return data
    else:
        print("No table found in the page source.")
    return None