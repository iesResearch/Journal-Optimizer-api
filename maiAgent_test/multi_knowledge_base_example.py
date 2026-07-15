#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多知識庫查詢範例
展示如何同時查詢多個知識庫

Author: AI Assistant
Date: 2024
"""

import os
from knowledge_base_chatbot import KnowledgeBaseChatbot


def single_knowledge_base_example():
    """單一知識庫範例（原有功能）"""
    print("\n" + "=" * 60)
    print("📚 範例 1: 單一知識庫查詢")
    print("=" * 60)
    
    chatbot = KnowledgeBaseChatbot(
        api_key="your_api_key",
        chatbot_id="your_chatbot_id",
        knowledge_base_id="your_knowledge_base_id",
        default_file_ids=["file_id_1", "file_id_2"]
    )
    
    print("✅ 使用單一知識庫配置")
    print(f"   知識庫 ID: your_knowledge_base_id")
    print(f"   檔案數量: 2")


def multiple_knowledge_bases_example():
    """多知識庫範例（新功能）"""
    print("\n" + "=" * 60)
    print("📚 範例 2: 多知識庫查詢")
    print("=" * 60)
    
    # 配置多個知識庫
    knowledge_bases = [
        {
            "knowledgeBaseId": "knowledge_base_id_1",
            "chatbotFileIds": ["file_id_1", "file_id_2"],
            "faqIds": [],
            "hasUserSelectedAll": "False"
        },
        {
            "knowledgeBaseId": "knowledge_base_id_2",
            "chatbotFileIds": ["file_id_3", "file_id_4", "file_id_5"],
            "faqIds": [],
            "hasUserSelectedAll": "False"
        },
        {
            "knowledgeBaseId": "knowledge_base_id_3",
            "chatbotFileIds": [],  # 可以是空的，查詢整個知識庫
            "faqIds": [],
            "hasUserSelectedAll": "True"  # 選擇全部檔案
        }
    ]
    
    chatbot = KnowledgeBaseChatbot(
        api_key="your_api_key",
        chatbot_id="your_chatbot_id",
        knowledge_bases=knowledge_bases
    )
    
    print("✅ 使用多知識庫配置")
    print(f"   知識庫數量: {len(knowledge_bases)}")
    for i, kb in enumerate(knowledge_bases, 1):
        print(f"   知識庫 {i}: {kb['knowledgeBaseId']} ({len(kb['chatbotFileIds'])} 個檔案)")
    
    # 串流查詢範例
    print("\n🔍 查詢範例:")
    question = "請總結所有文檔的關鍵資訊"
    print(f"問題: {question}")
    print("回應: ", end="", flush=True)
    
    for chunk in chatbot.query_stream(question):
        content = chunk.get("content", "")
        if content:
            print(content, end="", flush=True)
        
        if chunk.get("done"):
            print("\n")
            break


def practical_use_case_example():
    """實際應用場景範例"""
    print("\n" + "=" * 60)
    print("🎯 範例 3: 實際應用場景")
    print("=" * 60)
    
    # 場景：跨部門知識查詢
    # - 技術文檔知識庫
    # - 產品說明知識庫
    # - 常見問題知識庫
    
    knowledge_bases = [
        {
            "knowledgeBaseId": "tech_docs_kb",
            "chatbotFileIds": ["api_doc.pdf", "architecture_doc.pdf"],
            "faqIds": [],
            "hasUserSelectedAll": "False"
        },
        {
            "knowledgeBaseId": "product_kb",
            "chatbotFileIds": ["product_manual.pdf", "user_guide.pdf"],
            "faqIds": [],
            "hasUserSelectedAll": "False"
        },
        {
            "knowledgeBaseId": "faq_kb",
            "chatbotFileIds": [],
            "faqIds": ["faq_1", "faq_2", "faq_3"],  # 可以指定特定的 FAQ
            "hasUserSelectedAll": "False"
        }
    ]
    
    print("📋 應用場景: 智能客服系統")
    print("   - 可同時查詢技術文檔、產品說明、常見問題")
    print("   - 提供更全面的答案")
    print("   - 減少知識盲點")
    
    chatbot = KnowledgeBaseChatbot(
        api_key=os.environ.get("MAIAGENT_API_KEY", ""),
        chatbot_id=os.environ.get("MAIAGENT_CHATBOT_ID", ""),
        knowledge_bases=knowledge_bases
    )
    
    print(f"\n✅ 配置完成，共 {len(knowledge_bases)} 個知識庫已就緒")


def comparison_example():
    """對比單一與多知識庫"""
    print("\n" + "=" * 60)
    print("⚖️  範例 4: 單一 vs 多知識庫對比")
    print("=" * 60)
    
    print("\n【單一知識庫模式】")
    print("優點:")
    print("  ✓ 設定簡單")
    print("  ✓ 適合單一主題查詢")
    print("  ✓ 回應速度較快")
    print("缺點:")
    print("  ✗ 無法跨知識庫查詢")
    print("  ✗ 知識範圍受限")
    
    print("\n【多知識庫模式】")
    print("優點:")
    print("  ✓ 可跨多個知識庫查詢")
    print("  ✓ 知識涵蓋更全面")
    print("  ✓ 適合複雜問題")
    print("  ✓ 支援部門間知識共享")
    print("缺點:")
    print("  ✗ 設定較複雜")
    print("  ✗ 可能回應時間稍長")


def configuration_guide():
    """配置指南"""
    print("\n" + "=" * 60)
    print("📖 配置指南")
    print("=" * 60)
    
    print("\n【步驟 1: 準備知識庫資訊】")
    print("需要收集:")
    print("  • 每個知識庫的 ID")
    print("  • 每個知識庫要查詢的檔案 ID 列表")
    print("  • （可選）FAQ ID 列表")
    
    print("\n【步驟 2: 建立配置】")
    print("```python")
    print("knowledge_bases = [")
    print("    {")
    print('        "knowledgeBaseId": "kb_id_1",')
    print('        "chatbotFileIds": ["file_1", "file_2"],')
    print('        "faqIds": [],')
    print('        "hasUserSelectedAll": "False"')
    print("    },")
    print("    # 更多知識庫...")
    print("]")
    print("```")
    
    print("\n【步驟 3: 初始化 Chatbot】")
    print("```python")
    print("chatbot = KnowledgeBaseChatbot(")
    print("    api_key='your_api_key',")
    print("    chatbot_id='your_chatbot_id',")
    print("    knowledge_bases=knowledge_bases  # 使用多知識庫")
    print(")")
    print("```")
    
    print("\n【步驟 4: 查詢】")
    print("```python")
    print("# 串流查詢")
    print("for chunk in chatbot.query_stream('你的問題'):")
    print("    print(chunk.get('content'), end='', flush=True)")
    print("")
    print("# 非串流查詢")
    print("response = chatbot.query_non_stream('你的問題')")
    print("print(response['content'])")
    print("```")


def main():
    """主程式"""
    print("\n" + "🚀 " + "=" * 56 + " 🚀")
    print("         MaiAgent 多知識庫查詢功能範例")
    print("🚀 " + "=" * 56 + " 🚀")
    
    # 顯示所有範例
    single_knowledge_base_example()
    multiple_knowledge_bases_example()
    practical_use_case_example()
    comparison_example()
    configuration_guide()
    
    print("\n" + "=" * 60)
    print("✅ 範例展示完成")
    print("=" * 60)
    print("\n💡 提示:")
    print("   1. 將上述範例中的 ID 替換為您實際的 ID")
    print("   2. 多知識庫模式向後相容，不影響現有單一知識庫程式碼")
    print("   3. 建議根據查詢需求選擇適合的模式")
    print("   4. 可以混合使用檔案 ID 和 FAQ ID")
    print("\n")


if __name__ == "__main__":
    main()

