# test/unit_tests.py
import unittest
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))

from processors import XMLProcessor

class TestXMLProcessor(unittest.TestCase):
    def test_process_workout_xml(self):
        content = """<?xml version="1.0"?>
<workout>
    <exercise>Bench Press</exercise>
    <sets>4</sets>
    <reps>12</reps>
</workout>"""
        
        result = XMLProcessor.process_file_content(content)
        
        self.assertEqual(result["data"]["workout"]["exercise"], "Bench Press")
        self.assertEqual(result["data"]["workout"]["sets"], 4)
        self.assertEqual(result["metadata"]["file_type"], "xml")

if __name__ == "__main__":
    unittest.main()