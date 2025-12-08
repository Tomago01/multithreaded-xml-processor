import threading
import queue
import time
from .utils import setup_logging

logger = setup_logging()

class TaskQueue:
    def __init__(self):
        self.queue = queue.Queue()
        self.processing_tasks = set()  # Sledování právě zpracovávaných úloh
        self.lock = threading.Lock()
        
    def put_task(self, file_path):
        """Přidání úlohy do fronty"""
        task = {
            "path": file_path,
            "added_time": time.time(),
            "id": str(hash(file_path))
        }
        
        with self.lock:
            if file_path not in self.processing_tasks:
                self.queue.put(task)
                self.processing_tasks.add(file_path)
                logger.info(f"Úloha přidána do fronty: {file_path}")
                return True
            else:
                logger.warning(f"Úloha již ve frontě: {file_path}")
                return False
    
    def get_task(self, timeout=None):
        """Získání úlohy z fronty"""
        try:
            task = self.queue.get(timeout=timeout)
            return task
        except queue.Empty:
            return None
    
    def task_done(self, task):
        """Označení úlohy jako dokončené"""
        with self.lock:
            self.processing_tasks.discard(task["path"])
        self.queue.task_done()
        logger.info(f"Úloha dokončena: {task['path']}")
    
    def get_size(self):
        """Aktuální velikost fronty"""
        return self.queue.qsize()