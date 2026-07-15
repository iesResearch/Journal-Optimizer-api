#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速測試：驗證 JWT 認證和搜索歷史記錄
"""

import jwt
import requests
import json
import time

TOKEN = os.environ.get("JWT_TEST_TOKEN", "")

print("=" * 70)
print("🔍 JWT 認證和搜索歷史快速測試")
print("=" * 70)

if not TOKEN:
    raise SystemExit("Please set JWT_TEST_TOKEN before running this script.")

# 1. 驗證 JWT 解析
print("\n1️⃣  驗證 JWT Token...")
try:
    payload = jwt.decode(TOKEN, options={"verify_signature": False})
    user_id = payload.get('id')
    print(f"   ✅ JWT 解析成功")
    print(f"   📧 Email: {payload.get('sub')}")
    print(f"   🆔 User ID: {user_id}")
    print(f"   👤 Permission: {payload.get('permission')}")
except Exception as e:
    print(f"   ❌ JWT 解析失敗: {e}")
    exit(1)

# 2. 調用 AI 串流查詢
print("\n2️⃣  調用 AI 串流查詢...")
print(f"   📍 URL: http://localhost:5000/api/query/stream")
print(f"   📝 Question: what journals are about monkeys")

url = "http://localhost:5000/api/query/stream"
headers = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {TOKEN}"
}
data = {
    "question": "what journals are about monkeys"
}

try:
    response = requests.post(url, headers=headers, json=data, stream=True, timeout=60)
    
    if response.status_code == 200:
        print(f"   ✅ 連接成功，開始接收串流...")
        
        issn_count = 0
        chat_id = None
        
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    data_str = line_str[6:]
                    try:
                        data_json = json.loads(data_str)
                        
                        # 顯示進度
                        if data_json.get('content'):
                            print(".", end="", flush=True)
                        
                        # 捕獲最終結果
                        if data_json.get('done'):
                            issn_count = len(data_json.get('issn_list', []))
                            chat_id = data_json.get('chat_id')
                            print()  # 換行
                            print(f"   ✅ 查詢完成！")
                            print(f"   📊 找到 {issn_count} 個期刊")
                            print(f"   💬 Chat ID: {chat_id}")
                            break
                    except:
                        pass
    else:
        print(f"   ❌ 請求失敗: {response.status_code}")
        print(f"   {response.text}")
        exit(1)
        
except Exception as e:
    print(f"   ❌ 錯誤: {e}")
    exit(1)

# 3. 檢查數據庫記錄
print("\n3️⃣  檢查數據庫記錄...")
print(f"   ⏳ 等待 2 秒讓數據庫寫入完成...")
time.sleep(2)

try:
    # 查詢最近的搜索記錄
    db_url = "http://localhost:8791/2025/ai-search-history"
    params = {
        "user_id": user_id,
        "page": 1,
        "page_size": 5
    }
    
    db_response = requests.get(db_url, params=params, timeout=10)
    
    if db_response.status_code == 200:
        result = db_response.json()
        total = result.get('total', 0)
        items = result.get('items', [])
        
        print(f"   📊 用戶 {user_id} 的搜索記錄：")
        print(f"   📝 總記錄數: {total}")
        
        if items:
            print(f"\n   最近的搜索：")
            for i, item in enumerate(items[:3], 1):
                print(f"   {i}. Query: {item.get('query')[:50]}...")
                print(f"      Time: {item.get('timestamp')}")
                print(f"      Results: {item.get('result_count')}")
                print()
            
            # 檢查是否有剛才的查詢
            latest = items[0]
            if 'monkeys' in latest.get('query', '').lower():
                print(f"   ✅ 成功！剛才的查詢已被記錄到數據庫！")
            else:
                print(f"   ⚠️  最新記錄不是剛才的查詢，可能需要等待更長時間")
        else:
            print(f"   ⚠️  沒有找到搜索記錄")
            print(f"   請檢查 Flask 服務的控制台輸出")
    else:
        print(f"   ❌ 查詢數據庫失敗: {db_response.status_code}")
        print(f"   {db_response.text}")
        
except Exception as e:
    print(f"   ❌ 錯誤: {e}")

# 總結
print("\n" + "=" * 70)
print("📋 測試總結")
print("=" * 70)
print("""
如果上面顯示 ✅ 成功！則表示：
1. JWT token 被正確解析
2. AI 查詢成功執行
3. 搜索歷史被正確記錄到數據庫

如果看到 ⚠️ 或 ❌，請檢查：
1. Flask 服務是否正在運行（端口 5000）
2. FastAPI 服務是否正在運行（端口 8791）
3. 數據庫連接是否正常
4. Flask 控制台輸出中是否有 [AUTH] 和 [DB] 日誌

詳細排查指南：docs/debug_jwt_authentication.md
""")
