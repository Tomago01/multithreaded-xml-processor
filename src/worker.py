import time
import threading
import json
from pathlib import Path
from .config import PROCESSING_DIR, DONE_DIR
from .utils import setup_logging
from .file_lock import FileLockManager
from .processors import get_processor

logger = setup_logging()

class Worker:
    def __init__(self, task_queue, file_lock_manager, worker_id=1):
        self.task_queue = task_queue
        self.file_lock_manager = file_lock_manager
        self.worker_id = worker_id
        self.running = False
        self.thread = None
    
    def start(self):
        """Spuštění worker vlákna"""
        self.running = True
        self.thread = threading.Thread(target=self._work_loop, daemon=True, name=f"Worker-{self.worker_id}")
        self.thread.start()
        logger.info(f"Worker {self.worker_id} spuštěn")
    
    def stop(self):
        """Zastavení worker vlákna"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        logger.info(f"Worker {self.worker_id} zastaven")
    
    def _work_loop(self):
        """Hlavní smyčka workeru"""
        while self.running:
            task = self.task_queue.get_task(timeout=1.0)
            if task:
                self._process_task(task)
            else:
                time.sleep(0.1)  # Krátký spánek když není práce
    
    def _process_task(self, task):
        """Zpracování jednotlivé úlohy"""
        file_path = Path(task["path"])
        logger.info(f"Worker {self.worker_id} zpracovává: {file_path.name}")
        
        try:
            # Získání locku pro soubor
            if not self.file_lock_manager.acquire_lock(str(file_path)):
                logger.error(f"Worker {self.worker_id}: Nelze získat lock pro {file_path}")
                self.task_queue.task_done(task)
                return
            
            # Čtení a zpracování souboru
            content = self._read_file(file_path)
            if content is None:
                self.file_lock_manager.release_lock(str(file_path))
                self.task_queue.task_done(task)
                return
            
            # Zpracování obsahu
            processor = get_processor(str(file_path))
            result = processor.process_file_content(content)
            
            # Uložení výsledku
            output_file = DONE_DIR / f"{file_path.stem}.json"
            self._save_result(result, output_file)
            
            # Uvolnění locku
            self.file_lock_manager.release_lock(str(file_path))
            
            # Úloha dokončena
            self.task_queue.task_done(task)
            logger.info(f"Worker {self.worker_id} dokončil: {file_path.name}")
            
        except Exception as e:
            logger.error(f"Worker {self.worker_id} chyba při zpracování {file_path}: {e}")
            self.file_lock_manager.release_lock(str(file_path))
            self.task_queue.task_done(task)
    
    def _read_file(self, file_path):
        """Čtení obsahu souboru"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            logger.error(f"Chyba při čtení souboru {file_path}: {e}")
            return None
    
    def _save_result(self, result, output_path):
        """Uložení výsledku jako JSON"""
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Chyba při ukládání výsledku {output_path}: {e}")