import time
import signal
import sys
from .utils import setup_logging
from .task_queue import TaskQueue
from .file_lock import FileLockManager
from .watcher import FileWatcher
from .worker import Worker
from .archiver import Archiver
from .config import PROCESSING_DELAY

logger = setup_logging()

class ProcessingServer:
    def __init__(self, num_workers=2):
        self.num_workers = num_workers
        self.task_queue = TaskQueue()
        self.file_lock_manager = FileLockManager()
        self.watcher = FileWatcher(self.task_queue, PROCESSING_DELAY)
        self.workers = [Worker(self.task_queue, self.file_lock_manager, i+1) 
                       for i in range(num_workers)]
        self.archiver = Archiver(self.file_lock_manager)
        self.running = False
    
    def start(self):
        """Spuštění celého serveru"""
        logger.info("Spouštění Processing Serveru...")
        self.running = True
        
        # Spuštění komponent
        self.watcher.start()
        self.archiver.start()
        for worker in self.workers:
            worker.start()
        
        logger.info(f"Processing Server spuštěn s {self.num_workers} workery")
        
        # Registrace handleru pro graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def stop(self):
        """Zastavení serveru"""
        logger.info("Zastavování Processing Serveru...")
        self.running = False
        
        self.watcher.stop()
        for worker in self.workers:
            worker.stop()
        self.archiver.stop()
        
        logger.info("Processing Server zastaven")
    
    def _signal_handler(self, signum, frame):
        """Handler pro signály ukončení"""
        logger.info(f"Obdržen signál {signum}, ukončování...")
        self.stop()
        sys.exit(0)
    
    def status(self):
        """Stav serveru"""
        return {
            "queue_size": self.task_queue.get_size(),
            "workers": self.num_workers,
            "running": self.running
        }

def main():
    """Hlavní funkce aplikace"""
    server = ProcessingServer(num_workers=3)
    
    try:
        server.start()
        
        # Hlavní smyčka
        while server.running:
            time.sleep(5)
            status = server.status()
            logger.info(f"Stav serveru: {status['queue_size']} úloh ve frontě")
            
    except KeyboardInterrupt:
        logger.info("Ukončování uživatelem...")
    finally:
        server.stop()

if __name__ == "__main__":
    main()