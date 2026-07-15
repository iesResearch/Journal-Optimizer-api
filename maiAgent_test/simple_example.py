#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
簡單的串流聊天機器人使用範例

這個檔案展示如何使用 StreamChatbot 類別進行基本的串流對話
"""

import os
from stream_chatbot import StreamChatbot


def simple_chat_example():
    """簡單的聊天範例"""
    
    # 配置設定
    API_KEY = os.environ.get("MAIAGENT_API_KEY", "")
    CHATBOT_ID = os.environ.get("MAIAGENT_CHATBOT_ID", "")
    
    # 初始化聊天機器人
    chatbot = StreamChatbot(api_key=API_KEY, chatbot_id=CHATBOT_ID)
    
    print("🤖 簡單串流聊天範例")
    print("=" * 30)
    
    # 範例對話
    messages = [
        "你好，請介紹一下自己",
        "什麼是人工智慧？",
        "謝謝你的回答"
    ]
    
    for i, message in enumerate(messages, 1):
        print(f"\n📝 問題 {i}: {message}")
        print("🤖 回答: ", end="", flush=True)
        
        # 使用串流模式
        for chunk in chatbot.send_message_stream(message):
            if chunk.get("error"):
                print(f"\n❌ 錯誤: {chunk['content']}")
                break
            
            content = chunk.get("content", "")
            if content:
                print(content, end="", flush=True)
                
            if chunk.get("done"):
                print()  # 換行
                break
        
        # 短暫暫停
        import time
        time.sleep(1)
    
    print("\n✅ 範例完成")


def interactive_simple_chat():
    """簡單的互動式聊天"""
    
    # 配置設定
    API_KEY = os.environ.get("MAIAGENT_API_KEY", "")
    CHATBOT_ID = os.environ.get("MAIAGENT_CHATBOT_ID", "")
    
    # 初始化聊天機器人
    chatbot = StreamChatbot(api_key=API_KEY, chatbot_id=CHATBOT_ID)
    
    print("💬 簡單互動式聊天")
    print("輸入 'exit' 結束對話")
    print("=" * 30)
    
    while True:
        try:
            user_input = input("\n您: ").strip()
            
            if user_input.lower() in ['exit', 'quit', '離開']:
                print("👋 再見！")
                break
            
            if not user_input:
                continue
            
            print("機器人: ", end="", flush=True)
            
            # 使用串流模式
            for chunk in chatbot.send_message_stream(user_input):
                if chunk.get("error"):
                    print(f"\n❌ 錯誤: {chunk['content']}")
                    break
                
                content = chunk.get("content", "")
                if content:
                    print(content, end="", flush=True)
                    
                if chunk.get("done"):
                    print()  # 換行
                    break
                    
        except KeyboardInterrupt:
            print("\n\n👋 再見！")
            break
        except Exception as e:
            print(f"\n❌ 發生錯誤: {str(e)}")


def main():
    """主程式"""
    print("🚀 簡單串流聊天機器人範例")
    print("=" * 40)
    print("請選擇:")
    print("1. 自動對話範例")
    print("2. 互動式聊天")
    print("3. 離開")
    
    while True:
        try:
            choice = input("\n請輸入選項 (1-3): ").strip()
            
            if choice == "1":
                simple_chat_example()
                break
            elif choice == "2":
                interactive_simple_chat()
                break
            elif choice == "3":
                print("👋 再見！")
                break
            else:
                print("❌ 無效選項，請重新選擇")
                
        except KeyboardInterrupt:
            print("\n\n👋 再見！")
            break
        except Exception as e:
            print(f"\n❌ 發生錯誤: {str(e)}")
            break


if __name__ == "__main__":
    main()
