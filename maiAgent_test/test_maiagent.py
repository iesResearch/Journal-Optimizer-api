import requests
import json
import random

# =================設定區=================
# 請填入您的真實 API Key
API_KEY = "您的_MAIAGENT_API_KEY_這裡" 

# 確認您的 Base URL (通常是這個，或者是 https://api.maiagent.ai/api/v1)
BASE_URL = "https://api.maiagent.ai/api" 
# =======================================

def get_auth_headers():
    """
    產生 Header，如果失敗請嘗試將 Bearer 改為 Api-Key
    """
    return {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }

def test_list_contacts():
    """測試 1: 嘗試獲取聯絡人列表"""
    print("\n[測試 1] 正在嘗試獲取聯絡人列表 (GET)...")
    
    # 根據文檔，路徑通常是 /chats/contact 或 /contacts
    # 先嘗試 /chats/contact
    url = f"{BASE_URL}/chats/contact"
    
    try:
        response = requests.get(url, headers=get_auth_headers(), params={"page": 1, "size": 5})
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ 成功連線！API 回傳內容範例：")
            # 印出前兩個結果方便查看結構
            if isinstance(data, list):
                print(json.dumps(data[:2], indent=2, ensure_ascii=False))
            elif isinstance(data, dict) and 'data' in data:
                print(json.dumps(data['data'][:2], indent=2, ensure_ascii=False))
            else:
                print(json.dumps(data, indent=2, ensure_ascii=False))
            return True
        else:
            print("❌ 失敗。API 回應：")
            print(response.text)
            return False
            
    except Exception as e:
        print(f"❌ 發生例外錯誤: {e}")
        return False

def test_create_contact():
    """測試 2: 嘗試建立一個測試聯絡人"""
    print("\n[測試 2] 正在嘗試建立聯絡人 (POST)...")
    
    url = f"{BASE_URL}/chats/contact"
    
    # 產生隨機 Email 避免重複錯誤
    rand_num = random.randint(1000, 9999)
    test_email = f"test_user_{rand_num}@example.com"
    
    payload = {
        "name": f"Test User {rand_num}",
        "email": test_email,
        "metadata": {
            "source": "connection_test"
        }
    }
    
    print(f"傳送 Payload: {json.dumps(payload)}")
    
    try:
        response = requests.post(url, headers=get_auth_headers(), json=payload)
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code in [200, 201]:
            data = response.json()
            print("✅ 建立成功！回傳資料：")
            print(json.dumps(data, indent=2, ensure_ascii=False))
            
            # 關鍵：確認 ID 在哪裡
            contact_id = data.get('id') or data.get('data', {}).get('id')
            if contact_id:
                print(f"🎯 取得 Contact ID: {contact_id}")
                print(">>> 這是您需要存入 DB 的欄位結構 <<<")
            else:
                print("⚠️ 警告：回應成功但找不到 'id' 欄位，請檢查上方 JSON 結構")
        else:
            print("❌ 建立失敗。API 回應：")
            print(response.text)
            
    except Exception as e:
        print(f"❌ 發生例外錯誤: {e}")

if __name__ == "__main__":
    print("=== 開始 MaiAgent API 連線測試 ===")
    
    # 先測列表，確認 Auth 是否正確
    success = test_list_contacts()
    
    if success:
        # 如果 Auth 正確，才測建立
        test_create_contact()
    else:
        print("\n⚠️ 獲取列表失敗，跳過建立測試。請先檢查 API Key 或 URL。")