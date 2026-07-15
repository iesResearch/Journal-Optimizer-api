#!/usr/bin/env python3
"""
Journal Publications API 测试脚本

用法:
    python test_journal_publications_api.py

环境变量:
    API_BASE_URL: API 基础 URL (默认: http://localhost:8791/2025)
"""

import requests
import sys
import os
from pathlib import Path

# 配置
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8791/2025")

def test_initialize_table():
    """测试初始化表"""
    print("\n" + "="*60)
    print("测试 1: 初始化资料表")
    print("="*60)
    
    url = f"{API_BASE_URL}/initialize-table"
    response = requests.post(url)
    
    print(f"URL: {url}")
    print(f"状态码: {response.status_code}")
    print(f"响应: {response.json()}")
    
    assert response.status_code == 200, "初始化失败"
    print("✓ 初始化成功")


def test_upload_file(file_path: str, year: int):
    """测试上传文件"""
    print("\n" + "="*60)
    print(f"测试 2: 上传文件 - {file_path}")
    print("="*60)
    
    if not Path(file_path).exists():
        print(f"⚠ 警告: 文件不存在 - {file_path}")
        print("跳过上传测试")
        return
    
    url = f"{API_BASE_URL}/upload"
    
    with open(file_path, 'rb') as f:
        files = {'file': f}
        data = {'year': year}
        response = requests.post(url, files=files, data=data)
    
    print(f"URL: {url}")
    print(f"年份: {year}")
    print(f"状态码: {response.status_code}")
    print(f"响应: {response.json()}")
    
    if response.status_code == 200:
        print("✓ 上传成功")
    else:
        print(f"✗ 上传失败: {response.json()}")


def test_get_statistics(year=None):
    """测试查询统计"""
    print("\n" + "="*60)
    print(f"测试 3: 查询统计" + (f" (年份: {year})" if year else " (所有年份)"))
    print("="*60)
    
    url = f"{API_BASE_URL}/statistics"
    params = {'year': year} if year else {}
    response = requests.get(url, params=params)
    
    print(f"URL: {url}")
    print(f"状态码: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"\n总记录数: {data['total_records']}")
        print("\n统计详情:")
        print(f"{'年份':<8} {'总数':<10} {'有 DOI':<10} {'DOI %':<10} {'有期刊':<10}")
        print("-" * 60)
        for stat in data['statistics']:
            print(f"{stat['year']:<8} {stat['no_of_pr']:<10} "
                  f"{stat['with_doi']:<10} {stat['doi_percentage']:<10.2f} "
                  f"{stat['with_journal_title']:<10}")
        print("✓ 查询成功")
    else:
        print(f"✗ 查询失败: {response.json()}")


def test_get_publications(year=None, has_doi=None, page=1, page_size=5):
    """测试查询出版物列表"""
    print("\n" + "="*60)
    print(f"测试 4: 查询出版物列表")
    print("="*60)
    
    url = f"{API_BASE_URL}/publications"
    params = {
        'page': page,
        'page_size': page_size
    }
    if year:
        params['year'] = year
    if has_doi is not None:
        params['has_doi'] = has_doi
    
    response = requests.get(url, params=params)
    
    print(f"URL: {url}")
    print(f"参数: {params}")
    print(f"状态码: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"\n总数: {data['total']}")
        print(f"当前页: {data['page']}/{data['total_pages']}")
        print(f"\n前 {len(data['publications'])} 笔数据:")
        for pub in data['publications'][:5]:
            print(f"  - PR ID: {pub['pr_id']}")
            print(f"    期刊: {pub['journal_matched'] or pub['journal_typed'] or 'N/A'}")
            print(f"    DOI: {pub['doi'] or 'N/A'}")
            print(f"    年份: {pub['year']}")
            print()
        print("✓ 查询成功")
    else:
        print(f"✗ 查询失败: {response.json()}")


def test_get_publication(pr_id: str):
    """测试查询单笔出版物"""
    print("\n" + "="*60)
    print(f"测试 5: 查询单笔出版物 - {pr_id}")
    print("="*60)
    
    url = f"{API_BASE_URL}/publications/{pr_id}"
    response = requests.get(url)
    
    print(f"URL: {url}")
    print(f"状态码: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print("\n出版物详情:")
        for key, value in data.items():
            print(f"  {key}: {value}")
        print("✓ 查询成功")
    elif response.status_code == 404:
        print("⚠ 找不到该出版物")
    else:
        print(f"✗ 查询失败: {response.json()}")


def test_api_health():
    """测试 API 连通性"""
    print("\n" + "="*60)
    print("测试 0: API 连通性测试")
    print("="*60)
    
    try:
        # 尝试访问 docs
        docs_url = API_BASE_URL.replace("/2025", "/docs")
        response = requests.get(docs_url, timeout=5)
        print(f"API 文档: {docs_url}")
        print(f"状态码: {response.status_code}")
        print("✓ API 服务正常运行")
        return True
    except requests.exceptions.RequestException as e:
        print(f"✗ 无法连接到 API 服务: {e}")
        print(f"\n请确保:")
        print(f"1. API 服务正在运行")
        print(f"2. API_BASE_URL 正确: {API_BASE_URL}")
        return False


def main():
    """主测试流程"""
    print("="*60)
    print("Journal Publications API 测试")
    print("="*60)
    print(f"API 基础 URL: {API_BASE_URL}")
    
    # 检查 API 连通性
    if not test_api_health():
        sys.exit(1)
    
    # 测试 1: 初始化表
    try:
        test_initialize_table()
    except Exception as e:
        print(f"✗ 初始化失败: {e}")
    
    # 测试 2: 上传文件 (如果文件存在)
    test_files = [
        ('2024_data.xlsx', 2024),
        ('test_data.csv', 2024),
    ]
    
    for file_path, year in test_files:
        try:
            test_upload_file(file_path, year)
        except Exception as e:
            print(f"✗ 上传失败: {e}")
    
    # 测试 3: 查询统计
    try:
        test_get_statistics()
    except Exception as e:
        print(f"✗ 查询统计失败: {e}")
    
    # 测试 4: 查询列表
    try:
        test_get_publications(page=1, page_size=5)
    except Exception as e:
        print(f"✗ 查询列表失败: {e}")
    
    # 测试 5: 查询单笔 (如果有数据)
    # try:
    #     test_get_publication("PR-2024-001")
    # except Exception as e:
    #     print(f"⚠ 查询单笔跳过: {e}")
    
    print("\n" + "="*60)
    print("测试完成!")
    print("="*60)
    print(f"\n查看完整 API 文档:")
    print(f"  {API_BASE_URL.replace('/2025', '/docs')}")


if __name__ == "__main__":
    main()

