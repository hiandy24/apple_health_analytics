import threading
import time
import json
from pathlib import Path
from typing import Dict, Optional
from datetime import datetime, timedelta

class TaskManager:
    """
    任务管理器，处理多用户并发访问时的任务状态管理
    """
    
    def __init__(self):
        # 任务信息存储 {task_id: {xml_path, created_time, expire_time, user_token}}
        self._tasks: Dict[str, Dict] = {}
        # 线程锁确保并发安全
        self._lock = threading.RLock()
        # 定期清理过期任务
        self._cleanup_thread = threading.Thread(target=self._cleanup_expired_tasks, daemon=True)
        self._cleanup_thread.start()
    
    def create_task(self, xml_path: str, retention_hours: int = 24, user_token: str = None, task_id: str = None) -> str:
        """
        创建新任务
        
        Args:
            xml_path: XML文件路径
            retention_hours: 保留小时数
            user_token: 用户标识符（可选）
            task_id: 任务ID（可选，如果不提供则自动生成）
            
        Returns:
            str: 任务ID
        """
        import uuid
        
        if task_id is None:
            task_id = str(uuid.uuid4())
            
        created_time = datetime.now()
        expire_time = created_time + timedelta(hours=retention_hours)
        
        with self._lock:
            self._tasks[task_id] = {
                'xml_path': xml_path,
                'created_time': created_time.isoformat(),
                'expire_time': expire_time.isoformat(),
                'user_token': user_token,
                'status': 'processing'
            }
        
        return task_id
    
    def get_task_info(self, task_id: str) -> Optional[Dict]:
        """
        获取任务信息
        
        Args:
            task_id: 任务ID
            
        Returns:
            Dict: 任务信息，如果任务不存在或已过期则返回None
        """
        with self._lock:
            if task_id not in self._tasks:
                return None
            
            task_info = self._tasks[task_id]
            
            # 检查是否过期
            expire_time = datetime.fromisoformat(task_info['expire_time'])
            if datetime.now() > expire_time:
                # 任务已过期，删除它
                del self._tasks[task_id]
                return None
            
            return task_info.copy()
    
    def update_task_status(self, task_id: str, status: str) -> bool:
        """
        更新任务状态
        
        Args:
            task_id: 任务ID
            status: 新状态
            
        Returns:
            bool: 是否更新成功
        """
        with self._lock:
            if task_id not in self._tasks:
                return False
            
            # 检查是否过期
            task_info = self._tasks[task_id]
            expire_time = datetime.fromisoformat(task_info['expire_time'])
            if datetime.now() > expire_time:
                del self._tasks[task_id]
                return False
            
            self._tasks[task_id]['status'] = status
            return True
    
    def delete_task(self, task_id: str) -> bool:
        """
        删除任务
        
        Args:
            task_id: 任务ID
            
        Returns:
            bool: 是否删除成功
        """
        with self._lock:
            if task_id in self._tasks:
                del self._tasks[task_id]
                return True
            return False
    
    def _cleanup_expired_tasks(self):
        """
        定期清理过期任务（后台线程运行）
        """
        while True:
            try:
                current_time = datetime.now()
                expired_tasks = []
                
                # 找出过期任务
                with self._lock:
                    for task_id, task_info in self._tasks.items():
                        expire_time = datetime.fromisoformat(task_info['expire_time'])
                        if current_time > expire_time:
                            expired_tasks.append(task_id)
                
                # 删除过期任务
                with self._lock:
                    for task_id in expired_tasks:
                        if task_id in self._tasks:
                            # 删除文件
                            try:
                                xml_path = Path(self._tasks[task_id]['xml_path'])
                                if xml_path.exists():
                                    # 删除XML文件所在的目录
                                    import shutil
                                    shutil.rmtree(xml_path.parent, ignore_errors=True)
                            except Exception:
                                pass
                            del self._tasks[task_id]
                
                # 等待一段时间再检查
                time.sleep(300)  # 5分钟检查一次
                
            except Exception:
                # 避免线程崩溃
                time.sleep(60)
    
    def get_active_tasks_count(self) -> int:
        """
        获取活跃任务数量
        
        Returns:
            int: 活跃任务数量
        """
        with self._lock:
            current_time = datetime.now()
            count = 0
            for task_info in self._tasks.values():
                expire_time = datetime.fromisoformat(task_info['expire_time'])
                if current_time <= expire_time:
                    count += 1
            return count

# 全局任务管理器实例
task_manager = TaskManager()
