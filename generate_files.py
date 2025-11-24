# generate_fitness_xml.py
import random
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).parent
INCOMING_DIR = BASE_DIR / "data" / "incoming"
INCOMING_DIR.mkdir(parents=True, exist_ok=True)

print("Generuji fitness XML soubory...")

def generate_workout_xml(file_id):
    xml_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<workout>
    <user_id>{random.randint(1000, 9999)}</user_id>
    <date>{datetime.now().strftime("%Y-%m-%d")}</date>
    <exercise>
        <name>{"Bench Press" if file_id % 2 == 0 else "Squat"}</name>
        <sets>{random.randint(3, 5)}</sets>
        <reps>{random.randint(8, 12)}</reps>
        <weight>{random.randint(40, 100)}</weight>
    </exercise>
    <calories_burned>{random.randint(200, 500)}</calories_burned>
</workout>"""

    filename = f"workout_{file_id:03d}.xml"
    filepath = INCOMING_DIR / filename
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(xml_content)
    return filepath

# Generuj 20 souborů
for i in range(1, 21):
    generate_workout_xml(i)
    if i % 5 == 0:
        print(f"Vytvořeno {i}/20 souborů")

print("Hotovo! Spusť: python src/main.py")