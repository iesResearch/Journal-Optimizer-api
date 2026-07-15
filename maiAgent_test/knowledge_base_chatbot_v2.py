#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
修復版：MaiAgent 知識庫聊天機器人邏輯層
✅ 修改為無狀態設計 (Stateless)：不再依賴記憶體儲存歷史，而是接收外部傳入的歷史紀錄
✅ 支援上下文注入：將資料庫讀出的歷史對話組合成 Prompt

Author: AI Assistant
Date: 2024
"""

import os
import json
import re
import uuid
import logging
from typing import Generator, Dict, Any, List, Optional, Tuple
from datetime import datetime

import requests

from maiagent import MaiAgentHelper

logger = logging.getLogger(__name__)

class KnowledgeBaseChatbot:
    """支援對話管理的知識庫聊天機器人 (邏輯層)"""
    
    @staticmethod
    def _extract_issn_list(text: str) -> List[str]:
        """從文本中提取所有 ISSN 號碼"""
        if not text:
            return []
        
        issn_list = []
        # 格式 1: XXXX-XXXX
        pattern1 = r'\b\d{4}-\d{3}[\dXx]\b'
        issn_list.extend(re.findall(pattern1, text))
        
        # 格式 2: XXXXXXXX (無連字符)
        pattern2 = r'(?:ISSN|eISSN|print ISSN|online ISSN)[:\s]+(\d{8})'
        matches2 = re.findall(pattern2, text, re.IGNORECASE)
        for match in matches2:
            issn_list.append(f"{match[:4]}-{match[4:]}")
        
        # 格式 3: 帶標籤的標準格式
        pattern3 = r'(?:ISSN|eISSN|print ISSN|online ISSN)[:\s]+(\d{4}-\d{3}[\dXx])'
        issn_list.extend(re.findall(pattern3, text, re.IGNORECASE))
        
        return list(dict.fromkeys(issn_list))  # 去重
    
    def __init__(
        self, 
        api_key: str, 
        chatbot_id: str, 
        knowledge_base_id: str = None,
        default_file_ids: Optional[List[str]] = None,
        knowledge_bases: Optional[List[Dict[str, Any]]] = None,
        system_prompt: str = None
    ):
        self.agent = MaiAgentHelper(api_key=api_key)
        self.chatbot_id = chatbot_id
        self.knowledge_base_id = knowledge_base_id
        self.default_file_ids = default_file_ids or []
        self.knowledge_bases = knowledge_bases
        self.system_prompt = system_prompt
        self.api_base_url = os.environ.get("MAIAGENT_API_BASE_URL", "https://api.maiagent.ai/api").rstrip('/')
        self._contact_cache: Dict[str, str] = {}
        self._chatbot_detail: Optional[Dict[str, Any]] = None
        self._api_inbox_id = os.environ.get("MAIAGENT_API_INBOX_ID")
        try:
            self._request_timeout = int(os.environ.get("MAIAGENT_HTTP_TIMEOUT", "10"))
        except ValueError:
            self._request_timeout = 10
    
    def create_conversation(self) -> str:
        """生成新的對話 ID"""
        return str(uuid.uuid4())
    
    def _build_message_with_history(
        self, 
        message: str, 
        history_messages: List[Dict[str, str]] = None,
        custom_prompt: str = None
    ) -> str:
        """
        構建包含歷史的完整訊息 (Context Injection)
        """
        prompt_to_use = custom_prompt if custom_prompt is not None else self.system_prompt
        parts = []
        
        # 1. 加入系統提示詞
        if prompt_to_use:
            parts.append(prompt_to_use)
            parts.append("")
        
        # 2. 注入歷史對話 (由 app.py 從資料庫讀取後傳入)
        if history_messages:
            parts.append("=== CONVERSATION HISTORY (context) ===")
            for msg in history_messages:
                role = "User" if msg.get("role") == "user" else "Assistant"
                content = msg.get("content", "")
                parts.append(f"{role}: {content}")
            parts.append("=== END OF HISTORY ===")
            parts.append("")
        
        # 3. 加入當前問題
        parts.append("=== CURRENT USER QUESTION ===")
        parts.append(message)
        
        return "\n".join(parts)

    def _get_rest_url(self, path: str) -> str:
        base = self.api_base_url.rstrip('/')
        relative = path.lstrip('/')
        return f"{base}/{relative}"

    def _rest_headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Api-Key {self.agent.api_key}",
            "Content-Type": "application/json"
        }

    def _fetch_chatbot_detail(self) -> Optional[Dict[str, Any]]:
        if self._chatbot_detail is not None:
            return self._chatbot_detail
        try:
            response = requests.get(
                self._get_rest_url(f"chatbots/{self.chatbot_id}/"),
                headers=self._rest_headers(),
                timeout=self._request_timeout
            )
            response.raise_for_status()
            self._chatbot_detail = response.json()
        except requests.RequestException as exc:
            logger.warning("無法載入 Chatbot 詳細資訊: %s", exc)
            self._chatbot_detail = None
        return self._chatbot_detail

    @staticmethod
    def _extract_api_inbox_id(chatbot_detail: Optional[Dict[str, Any]]) -> Optional[str]:
        if not isinstance(chatbot_detail, dict):
            return None

        def append_inbox(items: List[Dict[str, Any]], inbox_candidate: Any) -> None:
            if isinstance(inbox_candidate, dict):
                items.append(inbox_candidate)

        inbox_candidates: List[Dict[str, Any]] = []
        raw_inboxes = chatbot_detail.get("inboxes")
        if isinstance(raw_inboxes, list):
            for inbox in raw_inboxes:
                append_inbox(inbox_candidates, inbox)
        append_inbox(inbox_candidates, chatbot_detail.get("inbox"))

        for key in ("webChats", "webChat", "channels"):
            block = chatbot_detail.get(key)
            if isinstance(block, list):
                for entry in block:
                    if isinstance(entry, dict):
                        nested = entry.get("inboxes")
                        if isinstance(nested, list):
                            for inbox in nested:
                                append_inbox(inbox_candidates, inbox)
                        else:
                            append_inbox(inbox_candidates, nested)

        for inbox in inbox_candidates:
            access_type = inbox.get("accessType") or inbox.get("access_type")
            if isinstance(access_type, str) and access_type.lower() == "api":
                inbox_id = inbox.get("id")
                if inbox_id:
                    return inbox_id
        return None

    def _ensure_api_inbox_id(self) -> str:
        if self._api_inbox_id:
            return self._api_inbox_id
        detail = self._fetch_chatbot_detail()
        inbox_id = self._extract_api_inbox_id(detail)
        if not inbox_id:
            raise RuntimeError("無法取得 Chatbot 的 API Inbox，請確認 Chatbot 設定")
        self._api_inbox_id = inbox_id
        return inbox_id

    def _fetch_contact_by_source(self, source_id: str) -> Optional[Dict[str, Any]]:
        url = self._get_rest_url("contacts/")
        params = {
            "sourceId": source_id,
            "source_id": source_id,
            "pagination": "false",
            "pageSize": 1
        }
        response = requests.get(
            url,
            headers=self._rest_headers(),
            params=params,
            timeout=self._request_timeout
        )
        response.raise_for_status()
        data = response.json()

        candidates: List[Dict[str, Any]] = []
        if isinstance(data, dict):
            if isinstance(data.get("results"), list):
                candidates = data["results"]
            elif all(key in data for key in ("id", "name")):
                candidates = [data]
        elif isinstance(data, list):
            candidates = data

        return candidates[0] if candidates else None

    def _create_contact(self, source_id: str, display_name: Optional[str]) -> Dict[str, Any]:
        inbox_id = self._ensure_api_inbox_id()
        payload = {
            "name": display_name or source_id,
            "sourceId": source_id,
            "source_id": source_id,
            "inboxes": [inbox_id],
            "metadata": {
                "source": "jo_management_api"
            }
        }
        response = requests.post(
            self._get_rest_url("contacts/"),
            headers=self._rest_headers(),
            json=payload,
            timeout=self._request_timeout
        )
        response.raise_for_status()
        return response.json()

    def _ensure_contact(self, user_id: str, user_name: Optional[str]) -> str:
        cache_key = str(user_id)
        if not cache_key:
            raise ValueError("缺少 user_id 無法建立聯絡人")
        if cache_key in self._contact_cache:
            return self._contact_cache[cache_key]

        contact = None
        fetch_error = None
        try:
            contact = self._fetch_contact_by_source(cache_key)
        except requests.RequestException as exc:
            fetch_error = exc
            logger.warning("查詢聯絡人失敗，將改為建立新聯絡人: %s", exc)

        if not contact:
            try:
                contact = self._create_contact(cache_key, user_name or cache_key)
            except requests.RequestException as exc:
                if fetch_error:
                    raise RuntimeError("查詢與建立聯絡人皆失敗") from exc
                raise RuntimeError("建立聯絡人失敗") from exc

        contact_id = contact.get("id")
        if not contact_id:
            raise RuntimeError("MaiAgent 聯絡人回應缺少 ID")
        self._contact_cache[cache_key] = contact_id
        return contact_id

    def _prepare_sender_context(
        self,
        user_id: Optional[str],
        user_name: Optional[str],
        client_ip: Optional[str]
    ) -> Tuple[str, Dict[str, Any]]:
        if not user_id:
            raise ValueError("user_id 為必填，無法建立聯絡人")
        contact_id = self._ensure_contact(str(user_id), user_name or str(user_id))
        metadata: Dict[str, Any] = {
            "source": "jo_management_api",
            "userId": str(user_id)
        }
        if user_name:
            metadata["userName"] = user_name
        if client_ip:
            metadata["clientIp"] = client_ip
        return contact_id, metadata

    @staticmethod
    def _extract_response_content(result: Any) -> str:
        if isinstance(result, dict):
            if 'content' in result:
                return result['content']
            message = result.get('message')
            if isinstance(message, dict) and 'content' in message:
                return message['content']
        return result if isinstance(result, str) else str(result)

    @staticmethod
    def _normalize_conversation_id(response_obj: Dict[str, Any], fallback: Optional[str]) -> Optional[str]:
        if not isinstance(response_obj, dict):
            return fallback
        return response_obj.get("conversationId") or response_obj.get("conversation_id") or fallback

    def query_stream(
        self, 
        message: str, 
        chat_id: Optional[str] = None,
        file_ids: Optional[List[str]] = None,
        custom_prompt: str = None,
        save_history: bool = True,
        history_messages: List[Dict[str, str]] = None,
        user_id: Optional[str] = None,
        user_name: Optional[str] = None,
        client_ip: Optional[str] = None,
    ) -> Generator[Dict[str, Any], None, None]:
        """串流查詢"""
        contact_id, metadata = self._prepare_sender_context(
            user_id=user_id,
            user_name=user_name,
            client_ip=client_ip
        )

        # 構建完整 Prompt
        final_message = self._build_message_with_history(
            message=message,
            history_messages=history_messages or [],
            custom_prompt=custom_prompt
        )
        
        full_response = ""
        
        try:
            # 準備調用參數
            kwargs = {
                "chatbot_id": self.chatbot_id,
                "message": final_message,
                "is_streaming": True,
                "conversation_id": chat_id,
                "sender_id": contact_id,
                "metadata": metadata
            }
            
            if self.knowledge_bases:
                kwargs["knowledge_bases"] = self.knowledge_bases
            else:
                query_file_ids = file_ids if file_ids is not None else self.default_file_ids
                query_file_ids = [fid for fid in query_file_ids if fid and fid.strip()]
                
                if not query_file_ids:
                    # 查詢全庫
                    kwargs["knowledge_bases"] = [{
                        "knowledgeBaseId": self.knowledge_base_id,
                        "chatbotFileIds": [],
                        "faqIds": [],
                        "hasUserSelectedAll": "True"
                    }]
                else:
                    kwargs["knowledge_base_id"] = self.knowledge_base_id
                    kwargs["chatbot_file_ids"] = query_file_ids

            # 調用 MaiAgent API
            stream = self.agent.generate_completion(**kwargs)
            
            # 處理串流回傳
            buffer = ""
            for chunk in stream:
                try:
                    if isinstance(chunk, dict):
                        json_data = chunk
                    elif isinstance(chunk, str):
                        buffer += chunk
                        try:
                            json_data = json.loads(buffer)
                            buffer = ""
                        except json.JSONDecodeError:
                            continue
                    else:
                        continue
                    
                    content = json_data.get("content", "")
                    done = json_data.get("done", False)
                    conversation_from_chunk = json_data.get("conversationId")
                    if conversation_from_chunk:
                        chat_id = conversation_from_chunk
                    
                    if content:
                        full_response += content
                        yield {
                            "status": "streaming",
                            "content": content,
                            "done": done,
                            "full_response": full_response,
                            "chat_id": chat_id
                        }
                    
                    if done:
                        issn_list = self._extract_issn_list(full_response)
                        yield {
                            "status": "success",
                            "message": "查詢完成",
                            "content": content,
                            "done": True,
                            "full_response": full_response,
                            "issn_list": issn_list,
                            "chat_id": chat_id
                        }
                        break
                        
                except Exception as e:
                    if isinstance(chunk, str) and chunk.strip():
                        full_response += chunk
                        yield {
                            "status": "streaming", 
                            "content": chunk, 
                            "done": False, 
                            "full_response": full_response, 
                            "chat_id": chat_id
                        }

        except Exception as e:
            yield {
                "status": "error",
                "content": f"❌ Error: {str(e)}",
                "done": True,
                "error": True,
                "chat_id": chat_id
            }

    def query_non_stream(
        self, 
        message: str, 
        chat_id: Optional[str] = None,
        file_ids: Optional[List[str]] = None,
        custom_prompt: str = None,
        save_history: bool = True,
        history_messages: List[Dict[str, str]] = None,
        user_id: Optional[str] = None,
        user_name: Optional[str] = None,
        client_ip: Optional[str] = None
    ) -> Dict[str, Any]:
        """非串流查詢"""
        contact_id, metadata = self._prepare_sender_context(
            user_id=user_id,
            user_name=user_name,
            client_ip=client_ip
        )

        final_message = self._build_message_with_history(
            message=message,
            history_messages=history_messages or [],
            custom_prompt=custom_prompt
        )
        
        try:
            kwargs = {
                "chatbot_id": self.chatbot_id,
                "message": final_message,
                "is_streaming": False,
                "conversation_id": chat_id,
                "sender_id": contact_id,
                "metadata": metadata,
                "return_full_response": True
            }
            
            # (邏輯同 stream 部分，簡化顯示)
            if self.knowledge_bases:
                kwargs["knowledge_bases"] = self.knowledge_bases
            else:
                query_file_ids = file_ids if file_ids is not None else self.default_file_ids
                query_file_ids = [fid for fid in query_file_ids if fid and fid.strip()]
                
                if not query_file_ids:
                    kwargs["knowledge_bases"] = [{
                        "knowledgeBaseId": self.knowledge_base_id,
                        "chatbotFileIds": [],
                        "faqIds": [],
                        "hasUserSelectedAll": "True"
                    }]
                else:
                    kwargs["knowledge_base_id"] = self.knowledge_base_id
                    kwargs["chatbot_file_ids"] = query_file_ids

            response = self.agent.generate_completion(**kwargs)
            response_content = self._extract_response_content(response)
            chat_id = self._normalize_conversation_id(response if isinstance(response, dict) else {}, chat_id)
            issn_list = self._extract_issn_list(response_content)
            
            return {
                "status": "success",
                "content": response_content,
                "done": True,
                "issn_list": issn_list,
                "chat_id": chat_id
            }
            
        except Exception as e:
            return {
                "status": "error",
                "content": f"❌ Error: {str(e)}",
                "done": True,
                "error": True,
                "issn_list": [],
                "chat_id": chat_id
            }
            
    # list_knowledge_base_files 方法保持不變...
    def list_knowledge_base_files(self) -> List[Dict[str, Any]]:
        try:
            return self.agent.list_knowledge_base_files(self.knowledge_base_id)
        except Exception:
            return []
