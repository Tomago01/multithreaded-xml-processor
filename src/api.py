from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import shutil
import json
import zipfile
import io
import time

app = FastAPI(title="XML to JSON Processor")

BASE_DIR = Path(__file__).parent.parent
INCOMING_DIR = BASE_DIR / "data" / "incoming"
DONE_DIR = BASE_DIR / "data" / "done"
WEB_DIR = BASE_DIR / "web"

INCOMING_DIR.mkdir(parents=True, exist_ok=True)
DONE_DIR.mkdir(parents=True, exist_ok=True)

current_session_files = set()

if not WEB_DIR.exists():
    raise RuntimeError(f"Web directory {WEB_DIR} neexistuje!")
app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")

@app.get("/", response_class=HTMLResponse)
def index():
    index_file = WEB_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="index.html nenalezen")
    return HTMLResponse(content=index_file.read_text(encoding="utf-8"))

def cleanup_done_dir():
    """Smazat všechny JSON soubory v DONE_DIR"""
    for file in DONE_DIR.glob("*.json"):
        try:
            file.unlink()
        except:
            pass
    current_session_files.clear()

@app.post("/upload-xml")
async def upload_xml(files: list[UploadFile] = File(...)):
    uploaded_files = []
    
    # Při novém uploadu smazat staré JSON soubory
    cleanup_done_dir()
    
    for file in files:
        if not file.filename.endswith(".xml"):
            raise HTTPException(status_code=400, detail=f"Pouze XML soubory: {file.filename}")
        
        # DŮLEŽITÉ: Použít dočasný soubor
        tmp_path = INCOMING_DIR / (file.filename + ".tmp")
        dest_path = INCOMING_DIR / file.filename
        
        print(f"🔵 Ukládám {file.filename} jako tmp: {tmp_path}")
        
        # 1. Uložit nejdříve do tmp
        with open(tmp_path, "wb") as f:
            shutil.copyfileobj(file.file, f)
        
        # 2. Přesunout (přejmenovat) na finální název
        tmp_path.rename(dest_path)
        print(f"✅ Přejmenováno {tmp_path.name} -> {dest_path.name}")
        
        # 3. Počkat chvíli, aby watcher neviděl soubor příliš brzy
        time.sleep(0.5)
        
        # JSON název (generuje externí program)
        json_file_name = file.filename.rsplit(".", 1)[0] + ".json"
        json_path = DONE_DIR / json_file_name
        
        # POZOR: Tohle by měl dělat externí program!
        # Vytvořit dummy JSON JEN pokud chceš okamžitou zpětnou vazbu
        dummy_data = {
            "source_file": file.filename,
            "status": "uploaded",
            "uploaded_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "message": "Soubor byl nahrán a čeká na zpracování externím programem"
        }
        
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(dummy_data, f, ensure_ascii=False, indent=2)
        
        current_session_files.add(json_file_name)
        uploaded_files.append(file.filename)
        
        print(f"📝 Vytvořen dummy JSON pro {file.filename}")
    
    # 4. Počkat na externí program (volitelné)
    print(f"⏳ Čekám na externí program... (3 sekundy)")
    time.sleep(3)
    
    return {
        "message": f"Nahráno {len(uploaded_files)} souborů", 
        "count": len(uploaded_files),
        "note": "Externí program zpracovává soubory na pozadí"
    }

@app.get("/files")
def list_files():
    # Načíst všechny JSONy z DONE_DIR
    json_files = []
    
    for json_path in DONE_DIR.glob("*.json"):
        try:
            # Zkontrolovat, zda je to reálný JSON od externího programu
            with open(json_path, 'r', encoding='utf-8') as f:
                content = json.load(f)
            
            # Rozlišit dummy vs reálný JSON
            if "status" in content and content.get("status") == "uploaded":
                # Je to dummy - zkusit najít lepší verzi
                xml_name = content.get("source_file", "").replace('.xml', '.json')
                real_json_path = DONE_DIR / xml_name
                
                if real_json_path.exists() and real_json_path.stat().st_size > json_path.stat().st_size:
                    # Existuje lepší verze, použít tu
                    continue
                
            json_files.append(json_path.name)
            current_session_files.add(json_path.name)
            
        except:
            # Neplatný JSON, přeskočit
            pass
    
    return {"files": sorted(json_files)}

@app.get("/files/{filename}")
def get_file(filename: str):
    file_path = DONE_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Soubor nenalezen")
    return FileResponse(path=file_path, filename=filename, media_type="application/json")

@app.get("/download-all")
def download_all():
    existing_files = [f for f in DONE_DIR.glob("*.json") if f.stat().st_size > 100]
    
    if not existing_files:
        raise HTTPException(status_code=404, detail="Žádné soubory ke stažení")
    
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        for file_path in existing_files:
            zip_file.write(file_path, file_path.name)
    
    zip_buffer.seek(0)
    
    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=json_files.zip"}
    )

# Nový endpoint pro kontrolu stavu
@app.get("/check-queue")
def check_queue():
    """Zkontrolovat, zda externí program pracuje"""
    incoming_files = [f.name for f in INCOMING_DIR.glob("*.xml")]
    done_files = [f.name for f in DONE_DIR.glob("*.json")]
    
    # Rozdělit na dummy vs reálné JSONy
    dummy_jsons = []
    real_jsons = []
    
    for json_file in done_files:
        json_path = DONE_DIR / json_file
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if data.get("status") == "uploaded":
                dummy_jsons.append(json_file)
            else:
                real_jsons.append(json_file)
        except:
            real_jsons.append(json_file)
    
    return {
        "incoming_files": incoming_files,
        "real_json_files": real_jsons,
        "dummy_json_files": dummy_jsons,
        "queue_size": len(incoming_files),
        "processed_count": len(real_jsons)
    }

# Endpoint pro manuální synchronizaci
@app.post("/sync-files")
async def sync_files():
    """Manuálně synchronizovat soubory s externím programem"""
    # 1. Najít XML soubory v incoming, které ještě nemají JSON
    xml_files = INCOMING_DIR.glob("*.xml")
    json_files = [f.name for f in DONE_DIR.glob("*.json")]
    
    synced = []
    for xml_path in xml_files:
        expected_json = xml_path.name.replace('.xml', '.json')
        
        if expected_json not in json_files:
            # Vytvořit dummy JSON
            dummy_path = DONE_DIR / expected_json
            dummy_data = {
                "source_file": xml_path.name,
                "status": "pending",
                "checked_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "message": "Čeká na zpracování externím programem"
            }
            
            with open(dummy_path, 'w', encoding='utf-8') as f:
                json.dump(dummy_data, f, ensure_ascii=False, indent=2)
            
            synced.append(xml_path.name)
    
    return {
        "message": f"Synchronizováno {len(synced)} souborů",
        "synced_files": synced
    }

@app.get("/files/{filename}/json")
def get_file_json(filename: str):
    file_path = DONE_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Soubor nenalezen")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    return JSONResponse(content=data)

@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "incoming_files": len(list(INCOMING_DIR.glob("*.xml"))),
        "json_files": len(list(DONE_DIR.glob("*.json"))),
        "session_files": len(current_session_files)
    }