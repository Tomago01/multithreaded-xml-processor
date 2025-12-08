import time
import threading
from pathlib import Path
from .config import INCOMING_DIR, PROCESSING_DIR, FILE_PATTERNS
from .utils import setup_logging, safe_move

logger = setup_logging()

class FileWatcher:
    def __init__(self, task_queue, processing_delay=2.0):  # Zvýšeno na 2 sekundy
        self.task_queue = task_queue
        self.processing_delay = processing_delay
        self.running = False
        self.thread = None
        
        # Ukládat názvy souborů
        self.processed_files = set()
        
        # Sledovat čas poslední modifikace
        self.file_timestamps = {}
    
    def start(self):
        self.running = True
        self.thread = threading.Thread(target=self._watch_loop, daemon=True)
        self.thread.start()
        logger.info("FileWatcher spuštěn")
    
    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        logger.info("FileWatcher zastaven")
    
    def _watch_loop(self):
        while self.running:
            try:
                self._scan_incoming_files()
                time.sleep(self.processing_delay)
            except Exception as e:
                logger.error(f"Chyba ve watch loop: {e}")
                time.sleep(self.processing_delay)
    
    def _scan_incoming_files(self):
        for pattern in FILE_PATTERNS:
            for file_path in INCOMING_DIR.glob(pattern):
                # Ignorovat .tmp soubory
                if file_path.name.endswith('.tmp'):
                    continue
                    
                if self._should_process_file(file_path):
                    self._process_new_file(file_path)
    
    def _should_process_file(self, file_path: Path) -> bool:
        """Kontrola zda soubor má být zpracován."""
        if not file_path.is_file():
            return False
        
        filename = file_path.name
        
        # Ignorovat již zpracované
        if filename in self.processed_files:
            return False
        
        try:
            # DŮLEŽITÉ: Kontrola velikosti
            if file_path.stat().st_size == 0:
                return False
            
            # DŮLEŽITÉ: Kontrola času od poslední modifikace
            # Čekat aspoň 1 sekundu od poslední změny
            current_time = time.time()
            file_mtime = file_path.stat().st_mtime
            
            if (current_time - file_mtime) < 1.0:
                # Soubor byl právě upraven, čekat
                logger.debug(f"Soubor {filename} byl právě upraven, čekám...")
                return False
            
            # Soubor je stabilní aspoň 1 sekundu
            return True
            
        except FileNotFoundError:
            # Soubor zmizel během kontroly
            return False
        except Exception as e:
            logger.error(f"Chyba při kontrole souboru {filename}: {e}")
            return False
    
    def _process_new_file(self, file_path: Path):
        """Přesune soubor do processing a vloží do task queue."""
        filename = file_path.name
        processing_path = PROCESSING_DIR / filename
        
        try:
            # Logovat informace o souboru
            file_size = file_path.stat().st_size
            file_age = time.time() - file_path.stat().st_mtime
            logger.info(f"Zpracovávám {filename} (velikost: {file_size}B, věk: {file_age:.1f}s)")
            
            # Přesunout
            safe_move(file_path, processing_path)
            
            # Přidat do fronty
            self.task_queue.put_task(str(processing_path))
            
            # Označit jako zpracovaný
            self.processed_files.add(filename)
            
            logger.info(f"Soubor {filename} přesunut do processing a zařazen do fronty.")
            
        except Exception as e:
            logger.exception(f"Chyba při zpracování souboru {filename}: {e}")