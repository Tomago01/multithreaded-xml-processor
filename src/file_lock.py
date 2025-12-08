import threading
import os
import time
from .utils import setup_logging

logger = setup_logging()

class FileLockManager:
    def __init__(self):
        self.locks = {}
        self.global_lock = threading.Lock()
    
    def acquire_lock(self, file_path):
        """Získání locku pro soubor"""
        with self.global_lock:
            if file_path not in self.locks:
                self.locks[file_path] = threading.Lock()
            
            lock = self.locks[file_path]
        
        acquired = lock.acquire(timeout=10)  # Timeout 10 sekund
        if acquired:
            logger.debug(f"Lock získán pro: {file_path}")
        else:
            logger.error(f"Timeout při získávání locku pro: {file_path}")
        
        return acquired
    
    def release_lock(self, file_path):
        """Uvolnění locku"""
        with self.global_lock:
            if file_path in self.locks:
                lock = self.locks[file_path]
                lock.release()
                logger.debug(f"Lock uvolněn pro: {file_path}")