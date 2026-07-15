import json
import os
from urllib.parse import urljoin
from typing import Union, Generator

import requests


class MaiAgentHelper:
    def __init__(
        self,
        api_key,
        base_url='https://api.maiagent.ai/api/v1/',
        storage_url='https://s3.ap-northeast-1.amazonaws.com/whizchat-media-prod-django.playma.app'
    ):
        self.api_key = api_key
        self.base_url = base_url
        self.storage_url = storage_url

    def create_conversation(self, web_chat_id):
        try:
            # 建立 conversation
            response = requests.post(
                url=f'{self.base_url}conversations/',
                headers={'Authorization': f'Api-Key {self.api_key}'},
                json={
                    'webChat': web_chat_id,
                },
            )
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            print(e)
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)

        return response.json()

    def send_message(self, conversation_id, content, attachments=None):
        try:
            # 傳送訊息
            response = requests.post(
                url=f'{self.base_url}messages/',
                headers={'Authorization': f'Api-Key {self.api_key}'},
                json={
                    'conversation': conversation_id,
                    'content': content,
                    'attachments': attachments or [],
                },
            )
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)

        return response.json()

    def get_upload_url(self, file_path, model_name, field_name='file'):
        assert os.path.exists(file_path), 'File does not exist'

        file_size = os.path.getsize(file_path)
        filename = os.path.basename(file_path)

        url = f'{self.base_url}upload-presigned-url/'

        headers = {'Authorization': f'Api-Key {self.api_key}', 'Content-Type': 'application/json'}

        payload = {'filename': filename, 'modelName': model_name, 'fieldName': field_name, 'fileSize': file_size}

        response = requests.post(url, headers=headers, data=json.dumps(payload))

        response.raise_for_status()

        if response.status_code == 200:
            return response.json()
        else:
            print(f'Error: {response.status_code}')
            print(response.text)
            return None


    def upload_file_to_s3(self, file_path, upload_data):
        with open(file_path, 'rb') as file:
            files = {'file': (os.path.basename(file_path), file)}
            data = {
                'key': upload_data['fields']['key'],
                'x-amz-algorithm': upload_data['fields']['x-amz-algorithm'],
                'x-amz-credential': upload_data['fields']['x-amz-credential'],
                'x-amz-date': upload_data['fields']['x-amz-date'],
                'policy': upload_data['fields']['policy'],
                'x-amz-signature': upload_data['fields']['x-amz-signature'],
            }

            response = requests.post(self.storage_url, data=data, files=files)

            if response.status_code == 204:
                print('File uploaded successfully')
                return upload_data['fields']['key']
            else:
                print(f'Error uploading file: {response.status_code}')
                print(response.text)
                return None

    def update_attachment(self, conversation_id, file_id, original_filename):
        url = f'{self.base_url}conversations/{conversation_id}/attachments/'

        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }

        payload = {
            'file': file_id,
            'filename': original_filename,
            'type': 'image',
        }

        try:
            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

        return response.json()
    
    def update_attachment_without_conversation(self, file_id, original_filename, type):
        url = f'{self.base_url}attachments/'

        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }

        payload = {
            'file': file_id,
            'filename': original_filename,
            'type': type,
        }

        try:
            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

        return response.json()

    def update_chatbot_files(self, chatbot_id, file_key, original_filename):
        url = f'{self.base_url}chatbots/{chatbot_id}/files/'

        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }

        payload = {'files': [{'file': file_key, 'filename': original_filename}]}

        try:
            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def upload_batch_qa_file(self, web_chat_id: str, file_key: str, original_filename: str):
        url = f'{self.base_url}web-chats/{web_chat_id}/batch-qas/'

        try:
            response = requests.post(
                url,
                headers={
                    'Authorization': f'Api-Key {self.api_key}',
                },
                json={
                    'file': file_key,
                    'filename': original_filename,
                },
            )
            response.raise_for_status()
            print('Successfully uploaded batch QA file')
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(3)
        except Exception as e:
            print(e)
            exit(3)

        return response.json()
    

    def download_batch_qa_excel(self, webchat_id: str, batch_qa_file_id: str):
        url = urljoin(self.base_url, f'web-chats/{webchat_id}/batch-qas/{batch_qa_file_id}/export-excel/')

        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }

        response = requests.get(url, headers=headers)

        if response.status_code == 200:
            content_disposition = response.headers.get('Content-Disposition')
            filename = 'chatbot_records.xlsx'
            if content_disposition:
                filename = content_disposition.split('filename=')[1].strip('"')

            with open(filename, 'wb') as f:
                f.write(response.content)
            print(f'Successfully downloaded: {filename}')
            return filename
        else:
            print(f'Error: {response.status_code}')
            print(response.text)
            return None

    def upload_attachment(self, conversation_id, file_path):
        upload_url = self.get_upload_url(file_path, 'attachment')
        file_key = self.upload_file_to_s3(file_path, upload_url)

        return self.update_attachment(conversation_id, file_key, os.path.basename(file_path))

    def upload_attachment_without_conversation(self, file_path, type):
        upload_url = self.get_upload_url(file_path, 'attachment')
        file_key = self.upload_file_to_s3(file_path, upload_url)
        return self.update_attachment_without_conversation(file_key, os.path.basename(file_path), type)

    def upload_knowledge_file(self, knowledge_base_id, file_path, original_filename=None):
        """上傳檔案到知識庫"""
        upload_url = self.get_upload_url(file_path, 'chatbot-file')
        file_key = self.upload_file_to_s3(file_path, upload_url)

        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/files/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }

        # 如果提供了原始檔案名稱，就使用它；否則使用檔案路徑的基礎名稱
        # 可用的解析器選項：
        # 1. MaiAgent Parser (預設) - ID: 535c5b86-0534-4d0a-abfe-82f3d37e769a
        # 2. MaiAgent Parser (Online) - ID: 2f5c171ba-daa2-40eb-b77d-97d0109251d5  
        # 3. MaiAgent Parser (Offline) - ID: bfa8dd08-3837-4e87-9f4b-e6dfff1dbdce
        filename = original_filename if original_filename else os.path.basename(file_path)
        payload = {'files': [{'file': file_key, 'filename': filename, "parser": "535c5b86-0534-4d0a-abfe-82f3d37e769a"}]}

        try:
            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def delete_knowledge_file(self, knowledge_base_id, file_id):
        """刪除知識庫檔案"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/files/{file_id}/'

        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }

        try:
            response = requests.delete(url, headers=headers)
            
            if response.status_code == 204:
                print(f'Successfully deleted knowledge file with ID: {file_id}')
                return True
            else:
                print(f'Error: {response.status_code}')
                print(response.text)
                # 拋出異常而不是只打印錯誤
                response.raise_for_status()
                
        except requests.exceptions.RequestException as e:
            print(f'刪除檔案時發生錯誤：{e}')
            raise e
        except Exception as e:
            print(f'未知錯誤：{e}')
            raise e

    # ========== 知識庫 CRUD 操作 ==========
    
    def create_knowledge_base(self, name, description=None, embedding_model=None, 
                            reranker_model=None, number_of_retrieved_chunks=12, 
                            sentence_window_size=2, enable_hyde=False, 
                            similarity_cutoff=0.0, enable_rerank=True, chatbots=None):
        """建立知識庫"""
        url = f'{self.base_url}knowledge-bases/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        payload = {
            'name': name,
            'description': description,
            'embedding_model': embedding_model,
            'reranker_model': reranker_model,
            'number_of_retrieved_chunks': number_of_retrieved_chunks,
            'sentence_window_size': sentence_window_size,
            'enable_hyde': enable_hyde,
            'similarity_cutoff': similarity_cutoff,
            'enable_rerank': enable_rerank,
            'chatbots': chatbots or []
        }
        
        # 移除 None 值
        payload = {k: v for k, v in payload.items() if v is not None}
        
        try:
            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def list_knowledge_bases(self):
        """列出所有知識庫"""
        url = f'{self.base_url}knowledge-bases/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def get_knowledge_base(self, knowledge_base_id):
        """獲取知識庫詳情"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def update_knowledge_base(self, knowledge_base_id, name=None, description=None, 
                            embedding_model=None, reranker_model=None, 
                            number_of_retrieved_chunks=None, sentence_window_size=None, 
                            enable_hyde=None, similarity_cutoff=None, enable_rerank=None, 
                            chatbots=None):
        """更新知識庫"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        payload = {}
        if name is not None:
            payload['name'] = name
        if description is not None:
            payload['description'] = description
        if embedding_model is not None:
            payload['embedding_model'] = embedding_model
        if reranker_model is not None:
            payload['reranker_model'] = reranker_model
        if number_of_retrieved_chunks is not None:
            payload['number_of_retrieved_chunks'] = number_of_retrieved_chunks
        if sentence_window_size is not None:
            payload['sentence_window_size'] = sentence_window_size
        if enable_hyde is not None:
            payload['enable_hyde'] = enable_hyde
        if similarity_cutoff is not None:
            payload['similarity_cutoff'] = similarity_cutoff
        if enable_rerank is not None:
            payload['enable_rerank'] = enable_rerank
        if chatbots is not None:
            payload['chatbots'] = chatbots
        
        try:
            response = requests.put(url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def delete_knowledge_base(self, knowledge_base_id):
        """刪除知識庫"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        try:
            response = requests.delete(url, headers=headers)
            response.raise_for_status()
            print(f'Successfully deleted knowledge base with ID: {knowledge_base_id}')
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def search_knowledge_base(self, knowledge_base_id, query):
        """搜尋知識庫內容"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/search/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        payload = {'query': query}
        
        try:
            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    # ========== 知識庫標籤 CRUD 操作 ==========
    
    def create_knowledge_base_label(self, knowledge_base_id, name):
        """建立知識庫標籤"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/labels/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        payload = {'name': name}
        
        try:
            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def list_knowledge_base_labels(self, knowledge_base_id):
        """列出知識庫標籤"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/labels/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def get_knowledge_base_label(self, knowledge_base_id, label_id):
        """獲取知識庫標籤詳情"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/labels/{label_id}/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def update_knowledge_base_label(self, knowledge_base_id, label_id, name):
        """更新知識庫標籤"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/labels/{label_id}/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        payload = {'name': name}
        
        try:
            response = requests.put(url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def delete_knowledge_base_label(self, knowledge_base_id, label_id):
        """刪除知識庫標籤"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/labels/{label_id}/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        try:
            response = requests.delete(url, headers=headers)
            response.raise_for_status()
            print(f'Successfully deleted knowledge base label with ID: {label_id}')
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    # ========== 知識庫檔案進階操作 ==========
    
    def list_knowledge_base_files(self, knowledge_base_id):
        """列出知識庫檔案"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/files/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def get_knowledge_base_file(self, knowledge_base_id, file_id):
        """獲取知識庫檔案詳情"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/files/{file_id}/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def update_knowledge_base_file_metadata(self, knowledge_base_id, file_id, labels=None, metadata=None):
        """更新知識庫檔案的標籤和元數據"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/files/{file_id}/update-metadata/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        payload = {}
        if labels is not None:
            payload['labels'] = labels
        if metadata is not None:
            payload['metadata'] = metadata
        
        try:
            response = requests.patch(url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def batch_delete_knowledge_base_files(self, knowledge_base_id, file_ids):
        """批次刪除知識庫檔案"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/files/batch-delete/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        payload = {'ids': file_ids}
        
        try:
            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()
            print(f'Successfully deleted {len(file_ids)} files')
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def batch_reparse_knowledge_base_files(self, knowledge_base_id, file_parsers):
        """批次重新解析知識庫檔案"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/files/batch-reparse/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        try:
            response = requests.patch(url, headers=headers, json=file_parsers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    # ========== 知識庫 FAQ CRUD 操作 ==========
    
    def create_knowledge_base_faq(self, knowledge_base_id, question, answer, labels=None):
        """建立知識庫 FAQ"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/faqs/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        payload = {
            'question': question,
            'answer': answer,
            'labels': labels or []
        }
        
        try:
            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def list_knowledge_base_faqs(self, knowledge_base_id):
        """列出知識庫 FAQ"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/faqs/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def get_knowledge_base_faq(self, knowledge_base_id, faq_id):
        """獲取知識庫 FAQ 詳情"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/faqs/{faq_id}/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def update_knowledge_base_faq(self, knowledge_base_id, faq_id, question=None, answer=None, labels=None):
        """更新知識庫 FAQ"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/faqs/{faq_id}/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        payload = {}
        if question is not None:
            payload['question'] = question
        if answer is not None:
            payload['answer'] = answer
        if labels is not None:
            payload['labels'] = labels
        
        try:
            response = requests.put(url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def delete_knowledge_base_faq(self, knowledge_base_id, faq_id):
        """刪除知識庫 FAQ"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/faqs/{faq_id}/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        try:
            response = requests.delete(url, headers=headers)
            response.raise_for_status()
            print(f'Successfully deleted knowledge base FAQ with ID: {faq_id}')
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def batch_delete_knowledge_base_faqs(self, knowledge_base_id, faq_ids=None):
        """批次刪除知識庫 FAQ"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/faqs/batch-delete/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        payload = {'ids': faq_ids or []}
        
        try:
            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()
            if faq_ids:
                print(f'Successfully deleted {len(faq_ids)} FAQs')
            else:
                print('Successfully deleted all FAQs')
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def update_knowledge_base_faq_metadata(self, knowledge_base_id, faq_id, labels=None, metadata=None):
        """更新知識庫 FAQ 的標籤和元數據"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/faqs/{faq_id}/update-metadata/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        payload = {}
        if labels is not None:
            payload['labels'] = labels
        if metadata is not None:
            payload['metadata'] = metadata
        
        try:
            response = requests.patch(url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    # ========== 知識庫文件操作 ==========
    
    def list_knowledge_base_documents(self, knowledge_base_id, chatbot_file_id):
        """列出知識庫文件"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/documents/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        params = {'chatbot_file_id': chatbot_file_id}
        
        try:
            response = requests.get(url, headers=headers, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def update_knowledge_base_document(self, knowledge_base_id, document_id, content=None, metadata=None):
        """更新知識庫文件"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/documents/{document_id}/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        payload = {}
        if content is not None:
            payload['content'] = content
        if metadata is not None:
            payload['metadata'] = metadata
        
        try:
            response = requests.put(url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def delete_knowledge_base_document(self, knowledge_base_id, document_id):
        """刪除知識庫文件"""
        url = f'{self.base_url}knowledge-bases/{knowledge_base_id}/documents/{document_id}/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }
        
        try:
            response = requests.delete(url, headers=headers)
            response.raise_for_status()
            print(f'Successfully deleted knowledge base document with ID: {document_id}')
        except requests.exceptions.RequestException as e:
            print(response.text)
            print(e)
            exit(1)
        except Exception as e:
            print(e)
            exit(1)

    def get_inbox_items(self):
        inbox_items = []

        url = f'{self.base_url}inboxes/'
        while True:
            try:
                response = requests.get(
                    url=url,
                    headers={'Authorization': f'Api-Key {self.api_key}'},
                )
                response.raise_for_status()
                inbox_items.extend(response.json()['results'])
            except requests.exceptions.RequestException as e:
                print(response.text)
                print(e)
                exit(1)
            except Exception as e:
                print(e)
                exit(1)

            url = response.json()['next']
            if url is None:
                break

        return inbox_items

    def display_inbox_items(self, inbox_items):
        for inbox_item in inbox_items:
            inbox_id = inbox_item['id']
            webchat_id = inbox_item['channel']['id']
            webchat_name = inbox_item['channel']['name']
            print(f'Inbox ID: {inbox_id}, Webchat ID: {webchat_id}, Webchat Name: {webchat_name}')

    def create_chatbot_completion(self, chatbot_id: str, content: str, attachments: list = None, conversation_id: str = None, is_streaming: bool = False) -> Union[dict, Generator]:
        """
        建立聊天機器人回應

        Args:
            chatbot_id: 聊天機器人 ID
            content: 訊息內容
            attachments: 附件列表
            conversation_id: 對話 ID
            is_streaming: 是否使用串流模式
            conversation_id: 指定要延續的對話 ID
            sender_id: 發送訊息的聯絡人 ID
            metadata: 附加在 message.metadata 的資訊
            return_full_response: 非串流模式時是否回傳完整 JSON

        Returns:
            串流模式時回傳 Generator，非串流模式回傳 dict
            回應格式: {
                "conversationId": str,
                "content": str,
                "done": bool
            }
        """
        url = f'{self.base_url}chatbots/{chatbot_id}/completions/'

        headers = {
            'Authorization': f'Api-Key {self.api_key}',
        }

        # attachments = ['497208e5-e6ba-4552-b878-1003d27eed50']
        
        payload = {
            'conversation': conversation_id,
            'message': {
                'content': content,
                'attachments': attachments or []
            },
            'is_streaming': is_streaming
        }

        try:
            if not is_streaming:
                return self._handle_non_streaming_completion(url, headers, payload, return_raw=True)
            return self._handle_streaming_completion(url, headers, payload)
                
        except requests.exceptions.RequestException as e:
            error_msg = f"請求失敗: {str(e)}"
            if hasattr(e, 'response') and e.response is not None:
                error_msg += f"\n回應內容: {e.response.text}"
            raise RuntimeError(error_msg)

    # def _handle_streaming_completion(self, url: str, headers: dict, payload: dict) -> Generator:
    #     """處理串流模式的回應"""
    #     response = requests.post(
    #         url,
    #         headers=headers,
    #         json=payload,
    #         stream=True
    #     )
    #     response.raise_for_status()
        
    #     client = sseclient.SSEClient(response)
    #     for event in client.events():
    #         if event.data:
    #             try:
    #                 data = json.loads(event.data)
    #                 yield data
    #             except json.JSONDecodeError as e:
    #                 print(f"JSON 解析失敗: {event.data}")
    #                 continue

    def generate_completion(
        self,
        chatbot_id: str,
        message: str,
        knowledge_base_id: str = None,
        chatbot_file_ids: list = None,
        knowledge_bases: list = None,
        is_streaming: bool = False,
        conversation_id: str = None,
        sender_id: str = None,
        metadata: dict = None,
        return_full_response: bool = False,
    ) -> Union[str, Generator]:
        """
        產生文件摘要或回答
        
        Args:
            chatbot_id: 聊天機器人 ID
            message: 要詢問的問題或指令
            knowledge_base_id: 知識庫 ID（單一知識庫，與 knowledge_bases 二選一）
            chatbot_file_ids: 要查詢的檔案 ID 列表（配合 knowledge_base_id 使用）
            knowledge_bases: 多個知識庫配置列表，格式：[
                {
                    "knowledgeBaseId": "知識庫ID",
                    "chatbotFileIds": ["檔案ID1", "檔案ID2"],
                    "faqIds": [],
                    "hasUserSelectedAll": "False"
                }
            ]
            is_streaming: 是否使用串流模式
            
        Returns:
            Union[str, Generator]: 非串流模式回傳 str，串流模式回傳 Generator
        """
        url = f'{self.base_url}chatbots/{chatbot_id}/completions/'
        
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
            'Content-Type': 'application/json'
        }
        
        # 處理知識庫配置
        if knowledge_bases is not None:
            # 使用多知識庫模式
            kb_list = knowledge_bases
        elif knowledge_base_id is not None:
            # 使用單一知識庫模式（向後相容）
            kb_list = [
                {
                    "knowledgeBaseId": knowledge_base_id,
                    "chatbotFileIds": chatbot_file_ids or [],
                    "faqIds": [],
                    "hasUserSelectedAll": "False"
                }
            ]
        else:
            raise ValueError("必須提供 knowledge_base_id 或 knowledge_bases 參數")
        
        payload = {
            "message": {
                "content": message,
                "queryMetadata": {
                    "labelRelations": None,
                    "knowledgeBases": kb_list
                }
            },
            "isStreaming": is_streaming
        }
        if conversation_id:
            payload["conversation"] = conversation_id
        if sender_id:
            payload["message"]["sender"] = sender_id
        if metadata:
            payload["message"]["metadata"] = metadata
        
        try:
            if is_streaming:
                print(f"串流請求 payload: {payload}")
                return self._handle_streaming_completion(url, headers, payload)
            response_data = self._handle_non_streaming_completion(
                url,
                headers,
                payload,
                return_raw=return_full_response
            )
            if return_full_response:
                return response_data
            return response_data

        except requests.exceptions.RequestException as e:
            error_msg = f"產生摘要請求失敗: {str(e)}"
            if hasattr(e, 'response') and e.response is not None:
                error_msg += f"\n回應內容: {e.response.text}"
            raise RuntimeError(error_msg)
        except Exception as e:
            raise RuntimeError(f"產生摘要時發生錯誤: {str(e)}")


    def _handle_non_streaming_completion(
        self,
        url: str,
        headers: dict,
        payload: dict,
        return_raw: bool = False
    ) -> Union[str, dict]:
        """處理非串流模式回應"""
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        result = response.json()
        if return_raw:
            return result
        return self._extract_completion_content(result)

    @staticmethod
    def _extract_completion_content(result: Union[str, dict]) -> str:
        """從 API 回應中擷取文字內容"""
        if isinstance(result, dict):
            if 'content' in result:
                return result['content']
            message = result.get('message')
            if isinstance(message, dict) and 'content' in message:
                return message['content']
            return str(result)
        return str(result)

    def _handle_streaming_completion(self, url: str, headers: dict, payload: dict) -> Generator:
        """處理串流模式的回應"""
        response = requests.post(
            url,
            headers=headers,
            json=payload,
            stream=True,
            timeout=15  # 避免無限等待導致串流卡住
        )
        response.raise_for_status()

        # 設定正確的編碼
        response.encoding = 'utf-8'
        
        # 直接讀取串流回應，解析 SSE 格式
        try:
            buffer = ""  # 用於緩衝不完整的 JSON 字串
            
            for line in response.iter_lines(decode_unicode=True):
                if line and line.startswith('data: '):
                    # 移除 'data: ' 前綴
                    json_str = line[6:]
                    
                    # 跳過空行或特殊事件
                    if json_str.strip() == '' or json_str.strip() == '[DONE]':
                        continue
                    
                    # 將 JSON 字串加入緩衝區
                    buffer += json_str
                    
                    try:
                        # 嘗試解析緩衝區中的 JSON
                        json_data = json.loads(buffer)
                        buffer = ""  # 清空緩衝區
                        
                        # 提取內容和完成狀態
                        content = json_data.get("content", "")
                        done = json_data.get("done", False)
                        conversation_id = json_data.get("conversationId")
                        
                        # 轉換為標準格式
                        standard_response = {
                            "content": content,
                            "done": done,
                            "conversationId": conversation_id
                        }
                        
                        yield standard_response
                        
                    except json.JSONDecodeError:
                        # 如果解析失敗，可能是 JSON 不完整，繼續累積
                        # 檢查是否包含完整的 JSON 結構
                        if buffer.count('{') > buffer.count('}') or buffer.count('"') % 2 != 0:
                            # JSON 不完整，繼續累積
                            continue
                        else:
                            # 可能是其他問題，記錄錯誤並清空緩衝區
                            print(f"JSON 解析失敗，清空緩衝區: {buffer[:100]}...")
                            buffer = ""
                            continue
                        
        except Exception as e:
            print(f"讀取串流時發生錯誤: {e}")
            # 如果串流失敗，嘗試讀取完整回應
            try:
                full_response = response.text
                yield {
                    "content": full_response,
                    "done": True,
                    "error": True
                }
            except:
                yield {
                    "content": f"串流處理錯誤: {str(e)}",
                    "done": True,
                    "error": True
                }
