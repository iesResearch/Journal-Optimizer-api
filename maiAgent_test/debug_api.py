#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
調試 API 返回內容
"""

import requests
import json

API_URL = "http://localhost:5000"

print("🔍 正在查詢 API...")
print("=" * 60)

try:
    response = requests.get(f"{API_URL}/api/files", timeout=10)
    
    print("📊 HTTP 狀態碼:", response.status_code)
    print("=" * 60)
    
    print("\n📄 原始響應內容:")
    print("-" * 60)
    print(response.text[:1000])  # 顯示前 1000 個字符
    print("-" * 60)
    
    print("\n📦 解析後的 JSON:")
    print("-" * 60)
    data = response.json()
    print(json.dumps(data, indent=2, ensure_ascii=False))
    print("-" * 60)
    
    print("\n🔍 檔案列表詳細分析:")
    print("-" * 60)
    if 'files' in data:
        files = data['files']
        print(f"檔案數量: {len(files)}")
        print(f"檔案列表類型: {type(files)}")
        
        for i, file_item in enumerate(files, 1):
            print(f"\n檔案 {i}:")
            print(f"  類型: {type(file_item)}")
            print(f"  內容: {file_item}")
            
            if isinstance(file_item, dict):
                print(f"  - id: {file_item.get('id', 'N/A')}")
                print(f"  - filename: {file_item.get('filename', 'N/A')}")
                print(f"  - status: {file_item.get('status', 'N/A')}")
    else:
        print("⚠️ 回應中沒有 'files' 欄位")
    
except Exception as e:
    print(f"❌ 錯誤: {e}")
    import traceback
    traceback.print_exc()

