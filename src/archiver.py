import time
import threading
from pathlib import Path
from .config import PROCESSING_DIR, ARCHIVE_DIR
from .utils import setup_logging, safe_move
from .file_lock import FileLockManager

logger = setup_logging()

class Archiver:
    def __init__(self, file_lock_manager, check_delay=2.0):
        self.file_lock_manager = file_lock_manager
        self.check_delay = check_delay
        self.running = False
        self.thread = None
    
    def start(self):
        """Spuštění archiver vlákna"""
        self.running = True
        self.thread = threading.Thread(target=self._archive_loop, daemon=True, name="Archiver")
        self.thread.start()
        logger.info("Archiver spuštěn")
    
    def stop(self):
        """Zastavení archiver vlákna"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        logger.info("Archiver zastaven")
    
    def _archive_loop(self):
        """Hlavní smyčka archivace"""
        while self.running:
            try:
                self._archive_completed_files()
                time.sleep(self.check_delay)
            except Exception as e:
                logger.error(f"Chyba v archive loop: {e}")
                time.sleep(self.check_delay)
    
    def _archive_completed_files(self):
        """Archivace dokončených souborů"""
        for file_path in PROCESSING_DIR.glob("*"):
            if file_path.is_file():
                # Kontrola zda soubor není zamčený (stále se nepracuje)
                if self._can_archive_file(file_path):
                    self._archive_file(file_path)
    
    def _can_archive_file(self, file_path):
        """Kontrola zda soubor může být archivován"""
        # Pokus o získání locku - pokud uspějeme, soubor není používán
        if self.file_lock_manager.acquire_lock(str(file_path)):
            self.file_lock_manager.release_lock(str(file_path))
            return True
        return False
    
    def _archive_file(self, file_path):
        """Archivace jednotlivého souboru"""
        try:
            archive_path = ARCHIVE_DIR / file_path.name
            if safe_move(file_path, archive_path):
                logger.info(f"Soubor archivován: {file_path.name} -> {archive_path}")
            else:
                logger.warning(f"Nelze archivovat soubor: {file_path.name}")
        except Exception as e:
            logger.error(f"Chyba při archivaci {file_path}: {e}")