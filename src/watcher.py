import time
import threading
from pathlib import Path
from config import INCOMING_DIR, PROCESSING_DIR, FILE_PATTERNS
from utils import setup_logging, safe_move

logger = setup_logging()

class FileWatcher:
    def __init__(self, task_queue, processing_delay=1.0):
        self.task_queue = task_queue
        self.processing_delay = processing_delay
        self.running = False
        self.thread = None
        self.processed_files = set()
    
    def start(self):
        """Spuštění watcher vlákna"""
        self.running = True
        self.thread = threading.Thread(target=self._watch_loop, daemon=True)
        self.thread.start()
        logger.info("FileWatcher spuštěn")
    
    def stop(self):
        """Zastavení watcher vlákna"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        logger.info("FileWatcher zastaven")
    
    def _watch_loop(self):
        """Hlavní smyčka sledování"""
        while self.running:
            try:
                self._scan_incoming_files()
                time.sleep(self.processing_delay)
            except Exception as e:
                logger.error(f"Chyba ve watch loop: {e}")
                time.sleep(self.processing_delay)
    
    def _scan_incoming_files(self):
        """Skenování příchozí složky pro nové soubory"""
        for pattern in FILE_PATTERNS:
            for file_path in INCOMING_DIR.glob(pattern):
                if self._should_process_file(file_path):
                    self._process_new_file(file_path)
    
    def _should_process_file(self, file_path):
        """Kontrola zda soubor má být zpracován"""
        return (file_path.is_file() and 
                file_path not in self.processed_files and
                file_path.stat().st_size > 0)
    
    def _process_new_file(self, file_path):
        """Zpracování nového souboru"""
        try:
            # Přesun do processing složky
            processing_path = PROCESSING_DIR / file_path.name
            if safe_move(file_path, processing_path):
                # Přidání úlohy do fronty
                if self.task_queue.put_task(str(processing_path)):
                    self.processed_files.add(file_path)
                    logger.info(f"Nový soubor detekován a přidán do fronty: {file_path.name}")
                else:
                    # Vrácení zpět pokud se nepodařilo přidat do fronty
                    safe_move(processing_path, file_path)
            else:
                logger.error(f"Nelze přesunout soubor: {file_path}")
                
        except Exception as e:
            logger.error(f"Chyba při zpracování nového souboru {file_path}: {e}")