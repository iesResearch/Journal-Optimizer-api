#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速查看知識庫檔案的腳本
"""

import requests
import json

API_URL = "http://localhost:5000"

print("🔍 正在查詢知識庫中的檔案...")
print("=" * 60)

try:
    response = requests.get(f"{API_URL}/api/files", timeout=10)
    data = response.json()
    
    if data.get('status') == 'success':
        files = data.get('files', [])
        
        if files:
            print(f"✅ 找到 {len(files)} 個檔案：\n")
            
            valid_files = []
            for i, file_info in enumerate(files, 1):
                try:
                    # 處理不同的返回格式
                    if isinstance(file_info, str):
                        # 如果是字符串，嘗試解析為 JSON
                        import json
                        file_info = json.loads(file_info)
                    
                    if isinstance(file_info, dict):
                        file_id = file_info.get('id', 'N/A')
                        filename = file_info.get('filename', 'N/A')
                        status = file_info.get('status', 'N/A')
                        
                        print(f"{i}. 檔案名稱: {filename}")
                        print(f"   檔案 ID: {file_id}")
                        print(f"   狀態: {status}")
                        print("-" * 60)
                        
                        if file_id != 'N/A':
                            valid_files.append({'id': file_id, 'filename': filename})
                    else:
                        print(f"{i}. ⚠️ 無法解析的檔案資訊: {file_info}")
                        print("-" * 60)
                        
                except Exception as e:
                    print(f"{i}. ⚠️ 解析檔案 {i} 時發生錯誤: {e}")
                    print(f"   原始資料: {file_info}")
                    print("-" * 60)
            
            # 生成配置建議
            if valid_files:
                print("\n📋 建議的 api_server.py 配置：")
                print("-" * 60)
                print("FILE_IDS = [")
                for file_info in valid_files:
                    file_id = file_info['id']
                    filename = file_info['filename']
                    print(f'    "{file_id}",  # {filename}')
                print("]")
                print("-" * 60)
            else:
                print("\n⚠️ 沒有找到有效的檔案 ID")
                
        else:
            print("❌ 知識庫中沒有檔案")
            print("請先在 MaiAgent 後台上傳檔案")
    else:
        print(f"❌ 查詢失敗: {data.get('message', '未知錯誤')}")
        
except requests.exceptions.ConnectionError:
    print("❌ 無法連接到 API 伺服器")
    print("請確認伺服器是否正在運行: python api_server.py")
except Exception as e:
    print(f"❌ 發生錯誤: {e}")

