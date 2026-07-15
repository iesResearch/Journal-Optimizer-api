#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试 AI 搜索历史功能
"""

import requests
import json
import time

# API URLs
AI_API_URL = "http://localhost:5000/api/query"
HISTORY_API_URL = "http://localhost:8791/2025/ai-search-history"

def test_ai_query_and_record(user_id, question):
    """测试 AI 查询并自动记录"""
    print(f"\n{'='*60}")
    print(f"测试 AI 查询: {question}")
    print(f"用户: {user_id}")
    print(f"{'='*60}")
    
    response = requests.post(
        AI_API_URL,
        json={
            "question": question,
            "user_id": user_id
        },
        headers={"Content-Type": "application/json"}
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ 查询成功")
        print(f"   Chat ID: {data.get('chat_id')}")
        print(f"   结果数量: {len(data.get('issn_list', []))}")
        print(f"   ISSN: {data.get('issn_list', [])}")
        return data
    else:
        print(f"❌ 查询失败: {response.status_code}")
        print(response.text)
        return None


def test_get_search_history(user_id=None, page=1, page_size=10):
    """测试获取搜索历史"""
    print(f"\n{'='*60}")
    print(f"测试获取搜索历史")
    if user_id:
        print(f"筛选用户: {user_id}")
    print(f"页码: {page}, 每页: {page_size}")
    print(f"{'='*60}")
    
    params = {
        "page": page,
        "page_size": page_size
    }
    if user_id:
        params["user_id"] = user_id
    
    response = requests.get(HISTORY_API_URL, params=params)
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ 获取成功")
        print(f"   总记录数: {data.get('total')}")
        print(f"   当前页: {data.get('page')}")
        print(f"   总页数: {data.get('total_pages')}")
        print(f"\n   搜索记录:")
        
        for item in data.get('items', []):
            print(f"   - ID: {item.get('id')}")
            print(f"     用户: {item.get('user_id')}")
            print(f"     查询: {item.get('query')}")
            print(f"     时间: {item.get('timestamp')}")
            print(f"     结果: {item.get('result_count')} 个")
            print(f"     参数: {item.get('search_params')}")
            print()
        
        return data
    else:
        print(f"❌ 获取失败: {response.status_code}")
        print(response.text)
        return None


def test_delete_record(record_id):
    """测试删除单条记录"""
    print(f"\n{'='*60}")
    print(f"测试删除记录: {record_id}")
    print(f"{'='*60}")
    
    response = requests.delete(f"{HISTORY_API_URL}/{record_id}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ {data.get('message')}")
        return True
    else:
        print(f"❌ 删除失败: {response.status_code}")
        print(response.text)
        return False


def main():
    print("\n" + "="*60)
    print("🧪 开始测试 AI 搜索历史功能")
    print("="*60)
    
    # 测试1: 执行几次 AI 查询
    print("\n📝 步骤 1: 执行多次 AI 查询")
    
    test_ai_query_and_record("user123", "what journals are about monkeys")
    time.sleep(1)
    
    test_ai_query_and_record("user123", "which journals publish research about cancer")
    time.sleep(1)
    
    test_ai_query_and_record("user456", "有哪些关于猴子的期刊")
    time.sleep(2)  # 等待数据库记录完成
    
    # 测试2: 获取所有搜索历史
    print("\n📝 步骤 2: 获取所有搜索历史")
    all_history = test_get_search_history(page=1, page_size=10)
    
    # 测试3: 获取特定用户的搜索历史
    print("\n📝 步骤 3: 获取 user123 的搜索历史")
    user_history = test_get_search_history(user_id="user123", page=1, page_size=5)
    
    # 测试4: 删除一条记录（如果有的话）
    if all_history and all_history.get('items'):
        print("\n📝 步骤 4: 删除第一条记录")
        first_record_id = all_history['items'][0]['id']
        test_delete_record(first_record_id)
        
        # 验证删除
        print("\n📝 步骤 5: 验证删除后的记录")
        test_get_search_history(page=1, page_size=10)
    
    print("\n" + "="*60)
    print("✅ 测试完成！")
    print("="*60)


if __name__ == "__main__":
    main()

