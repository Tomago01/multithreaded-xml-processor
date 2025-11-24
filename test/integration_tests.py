# test/integration_tests.py
import unittest
import tempfile
import json
from pathlib import Path
import sys
import os

# Přidání src do Python path
project_root = Path(__file__).parent.parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))

from task_queue import TaskQueue
from file_lock import FileLockManager
from worker import Worker
from processors import get_processor

class TestIntegration(unittest.TestCase):
    def test_xml_processing_integration(self):
        """Test kompletního zpracování XML"""
        xml_content = """<?xml version="1.0"?>
<workout>
    <exercise>Bench Press</exercise>
    <sets>4</sets>
    <reps>12</reps>
</workout>"""
        
        processor = get_processor("test.xml")
        result = processor.process_file_content(xml_content)
        
        self.assertEqual(result["data"]["workout"]["exercise"], "Bench Press")
        self.assertEqual(result["data"]["workout"]["sets"], 4)
        self.assertEqual(result["metadata"]["file_type"], "xml")
    
    def test_get_processor_always_returns_xml(self):
        """Test že get_processor vždy vrací XMLProcessor"""
        processor1 = get_processor("test.xml")
        processor2 = get_processor("test.txt")  # I když je .txt
        processor3 = get_processor("test.anything")
        
        # VŠECHNY by měly vracet XMLProcessor
        self.assertEqual(processor1.__class__.__name__, "XMLProcessor")
        self.assertEqual(processor2.__class__.__name__, "XMLProcessor")
        self.assertEqual(processor3.__class__.__name__, "XMLProcessor")
    
    def test_system_integration(self):
        """Test celého systému - fronta + locky"""
        task_queue = TaskQueue()
        lock_manager = FileLockManager()
        
        # Test XML souboru
        task_path = "/test/workout.xml"
        self.assertTrue(task_queue.put_task(task_path))
        
        task = task_queue.get_task(timeout=1)
        self.assertIsNotNone(task)
        
        # Test locku
        self.assertTrue(lock_manager.acquire_lock(task_path))
        lock_manager.release_lock(task_path)
        
        task_queue.task_done(task)

if __name__ == "__main__":
    unittest.main()