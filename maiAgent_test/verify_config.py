#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
驗證 API 伺服器配置
"""

import sys
import os

# 添加當前目錄到路徑
sys.path.insert(0, os.path.dirname(__file__))

print("=" * 60)
print("🔍 正在檢查 API 伺服器配置...")
print("=" * 60)

try:
    # 讀取 api_server.py 的配置
    with open('api_server.py', 'r', encoding='utf-8') as f:
        content = f.read()
        
    # 提取配置值
    import re
    
    api_key_match = re.search(r'API_KEY = os\.environ\.get\("MAIAGENT_API_KEY", "([^"]+)"\)', content)
    chatbot_id_match = re.search(r'CHATBOT_ID = os\.environ\.get\("MAIAGENT_CHATBOT_ID", "([^"]+)"\)', content)
    kb_id_match = re.search(r'KNOWLEDGE_BASE_ID = os\.environ\.get\("MAIAGENT_KB_ID", "([^"]+)"\)', content)
    file_ids_match = re.search(r'FILE_IDS = (.*?)(?:\n|#)', content)
    
    print("\n📋 當前 api_server.py 配置：")
    print("-" * 60)
    
    if api_key_match:
        api_key = api_key_match.group(1)
        print(f"✅ API_KEY: {api_key[:15]}...{api_key[-10:]}")
    else:
        print("❌ 找不到 API_KEY")
        
    if chatbot_id_match:
        chatbot_id = chatbot_id_match.group(1)
        print(f"✅ CHATBOT_ID: {chatbot_id}")
    else:
        print("❌ 找不到 CHATBOT_ID")
        
    if kb_id_match:
        kb_id = kb_id_match.group(1)
        print(f"✅ KNOWLEDGE_BASE_ID: {kb_id}")
    else:
        print("❌ 找不到 KNOWLEDGE_BASE_ID")
        
    if file_ids_match:
        file_ids = file_ids_match.group(1).strip()
        print(f"✅ FILE_IDS: {file_ids}")
        if file_ids == "None":
            print("   💡 配置說明: None = 查詢整個知識庫")
    else:
        print("❌ 找不到 FILE_IDS")
    
    print("-" * 60)
    
    # 驗證配置
    print("\n🔍 配置驗證：")
    print("-" * 60)
    
    expected_api_key = os.environ.get("MAIAGENT_API_KEY", "")
    expected_chatbot = os.environ.get("MAIAGENT_CHATBOT_ID", "")
    expected_kb = os.environ.get("MAIAGENT_KB_ID", "")
    
    if api_key_match and api_key_match.group(1) == expected_api_key:
        print("✅ API_KEY 正確")
    else:
        print(f"❌ API_KEY 不正確")
        print(f"   預期: {expected_api_key}")
        print(f"   實際: {api_key_match.group(1) if api_key_match else 'N/A'}")
    
    if chatbot_id_match and chatbot_id_match.group(1) == expected_chatbot:
        print("✅ CHATBOT_ID 正確")
    else:
        print(f"❌ CHATBOT_ID 不正確")
        print(f"   預期: {expected_chatbot}")
        print(f"   實際: {chatbot_id_match.group(1) if chatbot_id_match else 'N/A'}")
    
    if kb_id_match and kb_id_match.group(1) == expected_kb:
        print("✅ KNOWLEDGE_BASE_ID 正確")
    else:
        print(f"❌ KNOWLEDGE_BASE_ID 不正確")
        print(f"   預期: {expected_kb}")
        print(f"   實際: {kb_id_match.group(1) if kb_id_match else 'N/A'}")
    
    if file_ids_match and file_ids_match.group(1).strip() == "None":
        print("✅ FILE_IDS 設置為 None（查詢整個知識庫）")
    else:
        print(f"⚠️  FILE_IDS 不是 None")
        print(f"   當前值: {file_ids_match.group(1) if file_ids_match else 'N/A'}")
        print(f"   💡 如果要查詢整個知識庫，建議設置為 None")
    
    print("-" * 60)
    
    # 檢查 Prompt 配置
    if 'hasUserSelectedAll' in content or 'SYSTEM_PROMPT' in content:
        print("\n✅ 找到 Prompt 配置")
        
        if 'hasUserSelectedAll' in content:
            print("✅ 支援 hasUserSelectedAll（查詢整個知識庫）")
    
    print("\n" + "=" * 60)
    print("📊 配置檢查完成")
    print("=" * 60)
    
    # 給出建議
    print("\n💡 建議：")
    all_correct = (
        api_key_match and api_key_match.group(1) == expected_api_key and
        chatbot_id_match and chatbot_id_match.group(1) == expected_chatbot and
        kb_id_match and kb_id_match.group(1) == expected_kb
    )
    
    if all_correct:
        print("✅ 所有配置正確！可以重啟伺服器進行測試。")
        print("\n🚀 重啟命令：")
        print("   python api_server.py")
    else:
        print("❌ 部分配置需要修正，請檢查上方標示為 ❌ 的項目")
        
except FileNotFoundError:
    print("❌ 找不到 api_server.py 文件")
    print("請在 maiAgent_test 目錄下執行此腳本")
except Exception as e:
    print(f"❌ 發生錯誤: {e}")
    import traceback
    traceback.print_exc()

