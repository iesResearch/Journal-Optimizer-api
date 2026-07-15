#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
修改版：使用 MaiAgent 原生對話管理的知識庫聊天機器人
✅ 使用 MaiAgent API 的 conversation_id 來管理對話歷史

Author: AI Assistant
Date: 2024
"""

import os
import json
import time
import re
import uuid
import logging
from typing import Generator, Dict, Any, List, Optional
from datetime import datetime
from maiagent import MaiAgentHelper


logger = logging.getLogger(__name__)


class KnowledgeBaseChatbot:
    """使用 MaiAgent 原生對話管理的知識庫聊天機器人"""
    
    @staticmethod
    def _extract_issn_list(text: str) -> List[str]:
        """
        從文本中提取所有 ISSN 號碼
        
        Args:
            text: 要提取 ISSN 的文本
            
        Returns:
            List[str]: 提取到的 ISSN 列表（去重）
        """
        if not text:
            return []
        
        issn_list = []
        
        # 正則表達式匹配 ISSN 格式
        # 格式 1: XXXX-XXXX（標準格式）
        pattern1 = r'\b\d{4}-\d{3}[\dXx]\b'
        matches1 = re.findall(pattern1, text)
        issn_list.extend(matches1)
        
        # 格式 2: XXXXXXXX（無連字符）
        pattern2 = r'(?:ISSN|eISSN|print ISSN|online ISSN)[:\s]+(\d{8})'
        matches2 = re.findall(pattern2, text, re.IGNORECASE)
        # 將 8 位數字格式化為標準格式
        for match in matches2:
            formatted = f"{match[:4]}-{match[4:]}"
            issn_list.append(formatted)
        
        # 格式 3: 帶有 ISSN 標籤的標準格式
        pattern3 = r'(?:ISSN|eISSN|print ISSN|online ISSN)[:\s]+(\d{4}-\d{3}[\dXx])'
        matches3 = re.findall(pattern3, text, re.IGNORECASE)
        issn_list.extend(matches3)
        
        # 去重並排序
        unique_issn = list(dict.fromkeys(issn_list))  # 保持順序的去重
        
        return unique_issn
    
    def __init__(
        self, 
        api_key: str, 
        chatbot_id: str, 
        knowledge_base_id: str = None,
        default_file_ids: Optional[List[str]] = None,
        knowledge_bases: Optional[List[Dict[str, Any]]] = None,
        system_prompt: str = None
    ):
        """
        初始化知識庫聊天機器人
        
        Args:
            api_key: MaiAgent API key
            chatbot_id: 聊天機器人 ID
            knowledge_base_id: 知識庫 ID（單一知識庫模式）
            default_file_ids: 預設要查詢的檔案 ID 列表（配合單一知識庫使用）
            knowledge_bases: 多個知識庫配置（多知識庫模式）
            system_prompt: 系統指示（全局 Prompt）
        """
        self.agent = MaiAgentHelper(api_key=api_key)
        self.chatbot_id = chatbot_id
        self.knowledge_base_id = knowledge_base_id
        self.default_file_ids = default_file_ids or []
        self.knowledge_bases = knowledge_bases
        self.system_prompt = system_prompt
    
    def query_stream(
        self, 
        message: str, 
        conversation_id: Optional[str] = None,
        contact_id: Optional[str] = None,
        file_ids: Optional[List[str]] = None,
        debug: bool = False,
        custom_prompt: str = None,
        save_history: bool = True
    ) -> Generator[Dict[str, Any], None, None]:
        """
        基於知識庫查詢（串流），使用 MaiAgent 原生對話管理
        
        Args:
            message: 使用者問題
            conversation_id: MaiAgent 的對話 ID（用於接續對話）
            contact_id: MaiAgent 的 Contact ID（用於識別使用者）
            file_ids: 要查詢的檔案 ID 列表
            debug: 是否啟用除錯模式
            custom_prompt: 自定義 Prompt
            save_history: 是否保存對話歷史到資料庫
            
        Yields:
            Dict[str, Any]: 標準化的串流回應資料
        """
        
        # 構建訊息（不再需要手動添加歷史，MaiAgent API 會自動處理）
        final_message = message
        if custom_prompt:
            final_message = f"{custom_prompt}\n\nUser Question: {message}"
        elif self.system_prompt:
            final_message = f"{self.system_prompt}\n\nUser Question: {message}"
        
        full_response = ""
        returned_conversation_id = None
        
        try:
            # 判斷使用單一或多知識庫模式
            if self.knowledge_bases is not None:
                stream = self.agent.generate_completion(
                    chatbot_id=self.chatbot_id,
                    message=final_message,
                    knowledge_bases=self.knowledge_bases,
                    conversation_id=conversation_id,
                    sender_id=contact_id,  # 傳入 contact_id 作為 sender_id
                    is_streaming=True
                )
            else:
                query_file_ids = file_ids if file_ids is not None else self.default_file_ids
                
                if query_file_ids:
                    query_file_ids = [fid for fid in query_file_ids if fid and fid.strip()]
                
                if not query_file_ids:
                    if debug:
                        logger.info("[DEBUG] 未指定檔案 ID，將查詢整個知識庫")
                    
                    knowledge_bases_config = [{
                        "knowledgeBaseId": self.knowledge_base_id,
                        "chatbotFileIds": [],
                        "faqIds": [],
                        "hasUserSelectedAll": "True"
                    }]
                    
                    stream = self.agent.generate_completion(
                        chatbot_id=self.chatbot_id,
                        message=final_message,
                        knowledge_bases=knowledge_bases_config,
                        conversation_id=conversation_id,
                        sender_id=contact_id,  # 傳入 contact_id 作為 sender_id
                        is_streaming=True
                    )
                else:
                    stream = self.agent.generate_completion(
                        chatbot_id=self.chatbot_id,
                        message=final_message,
                        knowledge_base_id=self.knowledge_base_id,
                        chatbot_file_ids=query_file_ids,
                        conversation_id=conversation_id,
                        sender_id=contact_id,  # 傳入 contact_id 作為 sender_id
                        is_streaming=True
                    )
            
            # 處理串流回應
            buffer = ""
            
            for chunk in stream:
                if debug:
                    logger.info("[DEBUG] 收到 chunk: %s", chunk)
                    logger.info("[DEBUG] chunk 類型: %s", type(chunk))
                    logger.info("=" * 50)
                
                try:
                    if isinstance(chunk, dict):
                        json_data = chunk
                    elif isinstance(chunk, str):
                        buffer += chunk
                        try:
                            json_data = json.loads(buffer)
                            buffer = ""
                        except json.JSONDecodeError:
                            if debug:
                                logger.info("[DEBUG] JSON 不完整，繼續累積: %s...", buffer[:100])
                            continue
                    else:
                        continue
                    
                    content = json_data.get("content", "")
                    done = json_data.get("done", False)
                    conv_id = json_data.get("conversation_id") or json_data.get("conversationId")
                    
                    if conv_id:
                        returned_conversation_id = conv_id
                    
                    if debug:
                        logger.info("[DEBUG] 提取的內容: %s", content)
                        logger.info("[DEBUG] 完成狀態: %s", done)
                        logger.info("[DEBUG] Conversation ID: %s", returned_conversation_id)
                    
                    if content:
                        full_response += content
                        
                        response_data = {
                            "status": "streaming",
                            "content": content,
                            "done": done,
                            "full_response": full_response,
                            "conversation_id": returned_conversation_id
                        }
                        yield response_data
                    
                    if done:
                        issn_list = self._extract_issn_list(full_response)
                        
                        final_response = {
                            "status": "success",
                            "message": "查詢完成",
                            "content": content,
                            "done": True,
                            "full_response": full_response,
                            "issn_list": issn_list,
                            "conversation_id": returned_conversation_id
                        }
                        yield final_response
                        break
                        
                except (json.JSONDecodeError, KeyError) as e:
                    if debug:
                        logger.info("[DEBUG] 解析資料失敗: %s, chunk: %s", e, chunk)
                    
                    if isinstance(chunk, str) and chunk.strip():
                        full_response += chunk
                        response_data = {
                            "status": "streaming",
                            "content": chunk,
                            "done": False,
                            "full_response": full_response,
                            "conversation_id": returned_conversation_id
                        }
                        yield response_data
                    continue
                        
        except Exception as e:
            error_response = {
                "status": "error",
                "content": f"❌ 錯誤: {str(e)}",
                "done": True,
                "error": True,
                "full_response": full_response,
                "issn_list": [],
                "conversation_id": returned_conversation_id
            }
            yield error_response
    
    def query_non_stream(
        self, 
        message: str, 
        conversation_id: Optional[str] = None,
        file_ids: Optional[List[str]] = None,
        custom_prompt: str = None,
        save_history: bool = True
    ) -> Dict[str, Any]:
        """
        基於知識庫查詢（非串流），使用 MaiAgent 原生對話管理
        
        Args:
            message: 使用者問題
            conversation_id: MaiAgent 的對話 ID
            file_ids: 要查詢的檔案 ID 列表
            custom_prompt: 自定義 Prompt
            save_history: 是否保存對話歷史
            
        Returns:
            Dict[str, Any]: 標準化的完整回應
        """
        
        final_message = message
        if custom_prompt:
            final_message = f"{custom_prompt}\n\nUser Question: {message}"
        elif self.system_prompt:
            final_message = f"{self.system_prompt}\n\nUser Question: {message}"
        
        try:
            if self.knowledge_bases is not None:
                response = self.agent.generate_completion(
                    chatbot_id=self.chatbot_id,
                    message=final_message,
                    knowledge_bases=self.knowledge_bases,
                    conversation_id=conversation_id,
                    is_streaming=False
                )
            else:
                query_file_ids = file_ids if file_ids is not None else self.default_file_ids
                
                if query_file_ids:
                    query_file_ids = [fid for fid in query_file_ids if fid and fid.strip()]
                
                if not query_file_ids:
                    knowledge_bases_config = [{
                        "knowledgeBaseId": self.knowledge_base_id,
                        "chatbotFileIds": [],
                        "faqIds": [],
                        "hasUserSelectedAll": "True"
                    }]
                    
                    response = self.agent.generate_completion(
                        chatbot_id=self.chatbot_id,
                        message=final_message,
                        knowledge_bases=knowledge_bases_config,
                        conversation_id=conversation_id,
                        is_streaming=False
                    )
                else:
                    response = self.agent.generate_completion(
                        chatbot_id=self.chatbot_id,
                        message=final_message,
                        knowledge_base_id=self.knowledge_base_id,
                        chatbot_file_ids=query_file_ids,
                        conversation_id=conversation_id,
                        is_streaming=False
                    )
            
            response_content = response if isinstance(response, str) else str(response)
            
            # 從回應中提取 conversation_id（如果有的話）
            returned_conversation_id = None
            if isinstance(response, dict):
                returned_conversation_id = response.get('conversation_id') or response.get('conversationId')
            
            issn_list = self._extract_issn_list(response_content)
            
            return {
                "status": "success",
                "content": response_content,
                "done": True,
                "issn_list": issn_list,
                "conversation_id": returned_conversation_id or conversation_id
            }
            
        except Exception as e:
            return {
                "status": "error",
                "content": f"❌ 錯誤: {str(e)}",
                "done": True,
                "error": True,
                "issn_list": [],
                "conversation_id": conversation_id
            }
    
    def list_knowledge_base_files(self) -> List[Dict[str, Any]]:
        """
        列出知識庫中的所有檔案
        
        Returns:
            List[Dict[str, Any]]: 檔案列表
        """
        try:
            return self.agent.list_knowledge_base_files(self.knowledge_base_id)
        except Exception as e:
            print(f"❌ 取得檔案列表失敗: {str(e)}")
            return []
