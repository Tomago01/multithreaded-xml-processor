# src/config.py
import os
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"

INCOMING_DIR = DATA_DIR / "incoming"
PROCESSING_DIR = DATA_DIR / "processing" 
DONE_DIR = DATA_DIR / "done"
ARCHIVE_DIR = DATA_DIR / "archive"

for directory in [INCOMING_DIR, PROCESSING_DIR, DONE_DIR, ARCHIVE_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# JEN XML!
PROCESSING_DELAY = 1.0
FILE_PATTERNS = ["*.xml"]
NUM_WORKERS = 3