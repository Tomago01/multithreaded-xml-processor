import logging
from config import BASE_DIR

def setup_logging():
    """Nastavení logování"""
    log_file = BASE_DIR / "processing_server.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )
    
    return logging.getLogger(__name__)

def safe_move(src, dst):
    """Bezpečné přesunutí souboru"""
    import shutil
    try:
        shutil.move(str(src), str(dst))
        return True
    except Exception as e:
        logging.error(f"Chyba při přesunu {src} -> {dst}: {e}")
        return False