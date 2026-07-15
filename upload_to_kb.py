import os
import time
import json
import asyncio
import aiohttp
import aiofiles
from datetime import datetime
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum
import logging
from collections import deque
import signal
import sys
import threading
from tqdm import tqdm

# Public-safe configuration: use environment variables instead of hardcoded secrets.
API_KEY = os.environ.get("MAIAGENT_API_KEY", "")
KNOWLEDGE_BASE_ID = os.environ.get("MAIAGENT_KB_ID", "")
FILES_DIRECTORY = os.environ.get("FILES_DIRECTORY", "")

@dataclass
class UploadConfig:
    max_concurrent_uploads: int = 10
    max_retries: int = 3
    retry_delay: float = 2.0
    timeout_seconds: int = 300
    
class UploadStatus(Enum):
    PENDING = "pending"
    UPLOADING = "uploading"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"

@dataclass
class FileUploadTask:
    file_path: str
    file_size: int
    status: UploadStatus = UploadStatus.PENDING
    error_message: Optional[str] = None
    upload_time: Optional[float] = None
    retry_count: int = 0
    knowledge_file_id: Optional[str] = None

class BatchFileUploaderAdvanced:
    def __init__(
        self,
        api_key: str,
        knowledge_base_id: str,
        config: UploadConfig,
        base_url: str = 'https://api.maiagent.ai/api/v1/',
        source_directory: str = None
    ):
        self.api_key = api_key
        self.knowledge_base_id = knowledge_base_id
        self.config = config
        self.base_url = base_url
        self.source_directory = source_directory
        
        self._checkpoint_lock = threading.Lock()
        self._completed_lock = threading.Lock()
        
        if source_directory:
            folder_name = os.path.basename(os.path.normpath(source_directory))
        else:
            folder_name = 'default'
        
        unique_dir_name = f"{folder_name}_{knowledge_base_id[:8]}"
        self.output_dir = os.path.join(os.path.dirname(__file__), 'upload_outputs', unique_dir_name)
        self.checkpoint_dir = os.path.join(self.output_dir, 'checkpoints')
        self.log_dir = os.path.join(self.output_dir, 'logs')
        self.report_dir = os.path.join(self.output_dir, 'reports')
        
        os.makedirs(self.checkpoint_dir, exist_ok=True)
        os.makedirs(self.log_dir, exist_ok=True)
        os.makedirs(self.report_dir, exist_ok=True)
        
        self.tasks_queue = deque()
        self.completed_tasks = []
        self.failed_tasks = []
        self.checkpoint_file = os.path.join(self.checkpoint_dir, "upload_checkpoint.json")
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(os.path.join(self.log_dir, f"upload_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
        self._shutdown = False
        signal.signal(signal.SIGINT, self._signal_handler)
        
    def _signal_handler(self, signum, frame):
        self.logger.info("Received interrupt signal. Saving checkpoint...")
        self._shutdown = True
        self.save_checkpoint()
        sys.exit(0)
    
    def scan_files(self, directory: str) -> List[FileUploadTask]:
        """掃描目錄並建立上傳任務列表"""
        tasks = []
        for root, _, files in os.walk(directory):
            for file in files:
                if file.endswith('.csv') and not file.startswith('.'):
                    file_path = os.path.join(root, file)
                    try:
                        file_size = os.path.getsize(file_path)
                        tasks.append(FileUploadTask(file_path, file_size))
                    except OSError as e:
                        self.logger.warning(f"Cannot access file {file_path}: {e}")
        
        return tasks
    
    def load_checkpoint(self) -> Optional[Dict[str, Any]]:
        """載入檢查點以恢復中斷的上傳"""
        if not os.path.exists(self.checkpoint_file):
            return None
            
        try:
            with open(self.checkpoint_file, 'r') as f:
                checkpoint_data = json.load(f)
                completed_count = len(checkpoint_data.get('completed_files', []))
                self.logger.info(f"Loaded checkpoint with {completed_count} completed files")
                return checkpoint_data
        except Exception as e:
            self.logger.error(f"Failed to load checkpoint: {e}")
            return None
    
    def save_checkpoint(self):
        """儲存當前進度"""
        with self._checkpoint_lock:
            existing_completed = set()
            existing_failed = []
            existing_file_id_mapping = {}
            
            if os.path.exists(self.checkpoint_file):
                try:
                    with open(self.checkpoint_file, 'r') as f:
                        existing_data = json.load(f)
                        existing_completed = set(existing_data.get('completed_files', []))
                        existing_failed = existing_data.get('failed_files', [])
                        existing_file_id_mapping = existing_data.get('file_id_mapping', {})
                except Exception as e:
                    self.logger.warning(f"Could not read existing checkpoint: {e}")
            
            all_completed = existing_completed
            all_completed.update([task.file_path for task in self.completed_tasks])
            
            failed_paths = set(item[0] if isinstance(item, (list, tuple)) else item for item in existing_failed)
            for task in self.failed_tasks:
                if task.file_path not in failed_paths:
                    existing_failed.append((task.file_path, task.error_message))
                    failed_paths.add(task.file_path)
            
            file_id_mapping = existing_file_id_mapping.copy()
            for task in self.completed_tasks:
                if task.knowledge_file_id:
                    file_id_mapping[task.file_path] = task.knowledge_file_id
            
            checkpoint_data = {
                'timestamp': datetime.now().isoformat(),
                'completed_files': list(all_completed),
                'file_id_mapping': file_id_mapping,
                'failed_files': existing_failed,
                'pending_files': [task.file_path for task in self.tasks_queue]
            }
            
            with open(self.checkpoint_file, 'w') as f:
                json.dump(checkpoint_data, f, indent=2)
            
            total_completed = len(all_completed)
            if total_completed % 100 == 0:
                self.logger.info(f"Checkpoint saved with {total_completed} total completed files")
    
    async def get_upload_url(self, session: aiohttp.ClientSession, file_path: str) -> Dict[str, Any]:
        """獲取預簽名上傳 URL"""
        url = f"{self.base_url}upload-presigned-url/"
        headers = {
            'Authorization': f'Api-Key {self.api_key}',
            'Content-Type': 'application/json'
        }
        
        file_size = os.path.getsize(file_path)
        filename = os.path.basename(file_path)
        
        payload = {
            'filename': filename,
            'modelName': 'chatbot-file',
            'fieldName': 'file',
            'fileSize': file_size
        }
        
        async with session.post(url, headers=headers, json=payload) as response:
            response.raise_for_status()
            return await response.json()
    
    async def upload_to_s3(self, session: aiohttp.ClientSession, file_path: str, upload_info: Dict[str, Any]) -> str:
        """上傳檔案到 S3"""
        async with aiofiles.open(file_path, 'rb') as f:
            file_data = await f.read()
        
        data = aiohttp.FormData()
        
        for key, value in upload_info['fields'].items():
            data.add_field(key, value)
        
        data.add_field('file', file_data, 
                      filename=os.path.basename(file_path),
                      content_type='text/csv')
        
        if 'url' not in upload_info:
            raise ValueError("Missing 'url' in upload_info response")
        
        upload_url = upload_info['url']
        
        async with session.post(upload_url, data=data) as response:
            if response.status == 204:
                return upload_info['fields']['key']
            else:
                error_text = await response.text()
                raise Exception(f"S3 upload failed: {response.status} - {error_text}")
    
    async def register_file(self, session: aiohttp.ClientSession, file_key: str, original_filename: str) -> Dict[str, Any]:
        """註冊檔案到知識庫"""
        url = f"{self.base_url}knowledge-bases/{self.knowledge_base_id}/files/"
        headers = {'Authorization': f'Api-Key {self.api_key}'}
        
        payload = {
            'files': [{
                'file': file_key,
                'filename': original_filename
            }]
        }
        
        async with session.post(url, headers=headers, json=payload) as response:
            response.raise_for_status()
            return await response.json()
    
    async def upload_single_file(self, session: aiohttp.ClientSession, task: FileUploadTask) -> FileUploadTask:
        """上傳單個檔案的完整流程"""
        start_time = time.time()
        
        for retry in range(self.config.max_retries):
            try:
                task.status = UploadStatus.UPLOADING
                
                upload_info = await self.get_upload_url(session, task.file_path)
                file_key = await self.upload_to_s3(session, task.file_path, upload_info)
                original_filename = os.path.basename(task.file_path)
                response = await self.register_file(session, file_key, original_filename)
                
                if response and isinstance(response, list) and len(response) > 0 and 'id' in response[0]:
                    task.knowledge_file_id = response[0]['id']
                
                task.status = UploadStatus.SUCCESS
                task.upload_time = time.time() - start_time
                
                with self._completed_lock:
                    if not any(t.file_path == task.file_path for t in self.completed_tasks):
                        self.completed_tasks.append(task)
                        self.save_checkpoint()
                
                return task
                
            except Exception as e:
                task.retry_count = retry + 1
                if retry < self.config.max_retries - 1:
                    await asyncio.sleep(self.config.retry_delay * (retry + 1))
                else:
                    task.status = UploadStatus.FAILED
                    task.error_message = str(e)
                    self.logger.error(f"Failed to upload {task.file_path}: {e}")
        
        return task
    
    async def upload_batch_async(self, tasks: List[FileUploadTask], progress_bar: tqdm):
        """異步批量上傳"""
        semaphore = asyncio.Semaphore(self.config.max_concurrent_uploads)
        
        async def upload_with_semaphore(task):
            async with semaphore:
                result = await self.upload_single_file(session, task)
                if result.status == UploadStatus.SUCCESS:
                    with self._completed_lock:
                        try:
                            self.tasks_queue.remove(task)
                        except ValueError:
                            pass
                
                progress_bar.update(1)
                if result.status == UploadStatus.SUCCESS:
                    progress_bar.set_postfix(success=progress_bar.n - len(self.failed_tasks), 
                                           failed=len(self.failed_tasks), 
                                           refresh=True)
                return result
        
        connector = aiohttp.TCPConnector(limit=self.config.max_concurrent_uploads)
        timeout = aiohttp.ClientTimeout(total=self.config.timeout_seconds)
        
        async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
            upload_tasks = []
            
            for task in tasks:
                if self._shutdown:
                    break
                upload_tasks.append(upload_with_semaphore(task))
            
            results = await asyncio.gather(*upload_tasks, return_exceptions=True)
            
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    tasks[i].status = UploadStatus.FAILED
                    tasks[i].error_message = str(result)
                    self.failed_tasks.append(tasks[i])
                    with self._completed_lock:
                        try:
                            self.tasks_queue.remove(tasks[i])
                        except ValueError:
                            pass
                elif result.status != UploadStatus.SUCCESS:
                    self.failed_tasks.append(result)
                    with self._completed_lock:
                        try:
                            self.tasks_queue.remove(result)
                        except ValueError:
                            pass
    
    async def run_upload(self, directory: str):
        """執行批量上傳主流程"""
        self.logger.info(f"Scanning directory: {directory}")
        self.logger.info(f"Output directory: {self.output_dir}")
        
        all_tasks = self.scan_files(directory)
        
        checkpoint = self.load_checkpoint()
        if checkpoint:
            self.logger.info("Found checkpoint, resuming upload...")
            completed_files = set(checkpoint.get('completed_files', []))
            all_tasks = [task for task in all_tasks if task.file_path not in completed_files]
        
        total_files = len(all_tasks)
        self.logger.info(f"Found {total_files} files to upload")
        
        if total_files == 0:
            self.logger.info("No files to upload")
            return
        
        self.tasks_queue = deque(all_tasks)
        all_upload_tasks = list(self.tasks_queue)
        
        if not self._shutdown:
            from tqdm.contrib.logging import logging_redirect_tqdm
            
            with logging_redirect_tqdm():
                with tqdm(total=len(all_upload_tasks), 
                         desc="Uploading CSV files",
                         unit="files",
                         ncols=120,
                         position=0,
                         leave=True,
                         file=sys.stdout) as progress_bar:
                    await self.upload_batch_async(all_upload_tasks, progress_bar)
        
        print()
        self.logger.info("Upload process completed")
        self.logger.info(f"Total files: {total_files}")
        self.logger.info(f"Successfully uploaded: {len(self.completed_tasks)}")
        self.logger.info(f"Failed uploads: {len(self.failed_tasks)}")
        
        self.save_final_report()
    
    def save_final_report(self):
        """儲存最終上傳報告"""
        report = {
            'summary': {
                'total_files': len(self.completed_tasks) + len(self.failed_tasks),
                'successful_uploads': len(self.completed_tasks),
                'failed_uploads': len(self.failed_tasks),
                'average_upload_time': sum(t.upload_time for t in self.completed_tasks if t.upload_time) / len(self.completed_tasks) if self.completed_tasks else 0
            },
            'successful_files': [
                {
                    'file_path': task.file_path,
                    'file_size': task.file_size,
                    'upload_time': task.upload_time,
                    'knowledge_file_id': task.knowledge_file_id
                }
                for task in self.completed_tasks
            ],
            'failed_files': [
                {
                    'file_path': task.file_path,
                    'error': task.error_message,
                    'retry_count': task.retry_count
                }
                for task in self.failed_tasks
            ]
        }
        
        report_file = os.path.join(self.report_dir, f"upload_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        self.logger.info(f"Final report saved to {report_file}")

async def main():
    assert API_KEY, 'Please set MAIAGENT_API_KEY'
    assert KNOWLEDGE_BASE_ID, 'Please set MAIAGENT_KB_ID'
    assert FILES_DIRECTORY, 'Please set FILES_DIRECTORY'
    
    config = UploadConfig(
        max_concurrent_uploads=10,
        max_retries=3,
        retry_delay=2.0,
        timeout_seconds=300
    )
    
    uploader = BatchFileUploaderAdvanced(API_KEY, KNOWLEDGE_BASE_ID, config, source_directory=FILES_DIRECTORY)
    await uploader.run_upload(FILES_DIRECTORY)

if __name__ == '__main__':
    asyncio.run(main())
