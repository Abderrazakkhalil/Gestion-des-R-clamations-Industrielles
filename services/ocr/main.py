# main.py
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from ocr_service import extract_text
import uuid
import os
import shutil
from pathlib import Path

app = FastAPI(title="OCR Microservice", version="1.0")

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Extensions d'images autorisées
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".webp"}

@app.get("/")
async def root():
    """Endpoint de test"""
    return {"message": "OCR Microservice is running", "version": "1.0"}

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}

@app.post("/ocr")
async def ocr_endpoint(file: UploadFile = File(...)):
    """
    Endpoint pour extraire le texte d'une image
    Supporte: français, arabe, anglais
    """
    # Validation de l'extension
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400, 
            detail=f"Format non supporté. Extensions autorisées: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    # Génération du chemin temporaire
    file_id = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, f"{file_id}{file_ext}")

    try:
        # Sauvegarde du fichier uploadé
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Extraction du texte
        result = extract_text(file_path)
        
        return JSONResponse(content={
            "id": file_id,
            "filename": file.filename,
            "text": result["text"],
            "languages_detected": result["languages"],
            "confidence": result["confidence"]
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur OCR: {str(e)}")
    
    finally:
        # Nettoyage du fichier temporaire
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception as e:
                print(f"[WARNING] Impossible de supprimer {file_path}: {e}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)