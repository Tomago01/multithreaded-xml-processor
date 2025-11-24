# src/processors.py
import xml.etree.ElementTree as ET
from datetime import datetime
from utils import setup_logging

logger = setup_logging()

class XMLProcessor:
    @staticmethod
    def process_file_content(content):
        """Zpracuje XML obsah a vrátí JSON-ready dictionary"""
        try:
            if content.startswith('\ufeff'):
                content = content[1:]
                
            root = ET.fromstring(content)
            xml_dict = XMLProcessor._xml_to_dict(root)
            
            return {
                "data": xml_dict,
                "metadata": {
                    "element_count": len(list(root.iter())),
                    "root_element": root.tag,
                    "processed_at": datetime.now().isoformat(),
                    "file_type": "xml"
                }
            }
        except ET.ParseError as e:
            logger.error(f"Chyba parsování XML: {e}")
            return XMLProcessor._error_response(f"Chyba parsování XML: {e}")
        except Exception as e:
            logger.error(f"Neočekávaná chyba: {e}")
            return XMLProcessor._error_response(f"Neočekávaná chyba: {e}")

    @staticmethod
    def _xml_to_dict(element):
        """Rekurzivně převádí XML element na dictionary"""
        if not list(element):
            text = element.text.strip() if element.text else ""
            return XMLProcessor._convert_value(text)
        
        result = {}
        
        if element.attrib:
            result["_attributes"] = element.attrib
        
        for child in element:
            child_data = XMLProcessor._xml_to_dict(child)
            
            if child.tag in result:
                if not isinstance(result[child.tag], list):
                    result[child.tag] = [result[child.tag]]
                result[child.tag].append(child_data)
            else:
                result[child.tag] = child_data
        
        return {element.tag: result}

    @staticmethod
    def _convert_value(text):
        """Převádí text na správný datový typ"""
        if not text:
            return ""
        if text.isdigit():
            return int(text)
        try:
            return float(text)
        except ValueError:
            return text

    @staticmethod
    def _error_response(error_message):
        """Vytvoří chybovou odpověď"""
        return {
            "error": error_message,
            "metadata": {
                "processed_at": datetime.now().isoformat(),
                "file_type": "xml"
            }
        }

def get_processor(file_path):
    """Vždy vrací XMLProcessor"""
    return XMLProcessor()