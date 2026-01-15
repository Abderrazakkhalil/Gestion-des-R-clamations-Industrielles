"""
main.py
--------
API REST FastAPI pour la transcription audio-texte.
Endpoint optimisé avec gestion d'erreurs, validation et streaming.
"""

from fastapi import FastAPI, File, UploadFile, HTTPException, Query
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import aiofiles
import os
import uuid
from pathlib import Path
from typing import Optional
import logging

from asr_service import transcribe_audio

# ----------------------------
# 🔹 Configuration
# ----------------------------
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# Formats audio supportés
ALLOWED_EXTENSIONS = {".wav", ".mp3", ".m4a", ".ogg", ".flac", ".webm"}
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100 MB

# Configuration du logger
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ----------------------------
# 🔹 Lifecycle management
# ----------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestion du cycle de vie de l'application"""
    logger.info("🚀 Démarrage du service ASR")
    yield
    logger.info("🛑 Arrêt du service ASR")

# ----------------------------
# 🔹 Initialisation FastAPI
# ----------------------------
app = FastAPI(
    title="ASR Microservice",
    version="2.0.0",
    description="API de transcription audio-texte haute performance (Faster-Whisper)",
    lifespan=lifespan
)

# CORS pour permettre les requêtes cross-origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ----------------------------
# 🔹 Fonctions utilitaires
# ----------------------------
def validate_audio_file(file: UploadFile) -> None:
    """Valide le fichier audio uploadé"""
    file_ext = Path(file.filename).suffix.lower()
    
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Format non supporté. Formats acceptés: {', '.join(ALLOWED_EXTENSIONS)}"
        )

async def save_upload_file(file: UploadFile) -> Path:
    """Sauvegarde le fichier uploadé de manière asynchrone"""
    file_id = str(uuid.uuid4())
    file_ext = Path(file.filename).suffix.lower()
    file_path = UPLOAD_DIR / f"{file_id}{file_ext}"
    
    try:
        async with aiofiles.open(file_path, 'wb') as f:
            content = await file.read()
            
            # Vérification de la taille
            if len(content) > MAX_FILE_SIZE:
                raise HTTPException(
                    status_code=413,
                    detail=f"Fichier trop volumineux. Taille max: {MAX_FILE_SIZE // (1024*1024)} MB"
                )
            
            await f.write(content)
        
        return file_path
    
    except Exception as e:
        if file_path.exists():
            file_path.unlink()
        raise HTTPException(status_code=500, detail=f"Erreur lors de la sauvegarde: {str(e)}")

# ----------------------------
# 🔹 Endpoints
# ----------------------------
@app.get("/")
async def root():
    """Endpoint de santé"""
    return {
        "service": "ASR Microservice",
        "status": "operational",
        "version": "2.0.0"
    }

@app.get("/health")
async def health_check():
    """Vérification de l'état du service"""
    return {"status": "healthy"}

@app.post("/asr")
async def asr_endpoint(
    file: UploadFile = File(..., description="Fichier audio à transcrire"),
    language: Optional[str] = Query(None, description="Code langue ISO (ex: 'fr', 'en')"),
    beam_size: int = Query(5, ge=1, le=10, description="Précision (1-10, défaut: 5)"),
    vad_filter: bool = Query(True, description="Filtrage de voix"),
    include_segments: bool = Query(False, description="Inclure les segments avec timestamps")
):
    """
    Transcrit un fichier audio en texte.
    
    **Paramètres:**
    - `file`: Fichier audio (wav, mp3, m4a, ogg, flac, webm)
    - `language`: Langue (optionnel, détection auto si non spécifié)
    - `beam_size`: Qualité de transcription (1=rapide, 10=précis)
    - `vad_filter`: Active la détection de parole
    - `include_segments`: Retourne les segments avec timestamps
    
    **Retour:**
    - `id`: Identifiant unique de la requête
    - `text`: Texte transcrit
    - `language`: Langue détectée
    - `confidence`: Score de confiance (0-1)
    - `duration`: Durée audio (secondes)
    - `segments`: Timestamps (si demandé)
    """
    file_path = None
    
    try:
        # Validation du fichier
        validate_audio_file(file)
        
        # Sauvegarde du fichier
        file_path = await save_upload_file(file)
        logger.info(f"📁 Fichier sauvegardé: {file_path}")
        
        # Transcription
        logger.info(f"🎙️ Transcription en cours...")
        result = transcribe_audio(
            str(file_path),
            language=language,
            beam_size=beam_size,
            vad_filter=vad_filter
        )
        
        # Préparation de la réponse
        response = {
            "id": file_path.stem,
            "text": result["text"],
            "language": result["language"],
            "confidence": result["confidence"],
            "duration": result["duration"],
            "segments_count": result["segments_count"]
        }
        
        # Ajout des segments si demandé
        if include_segments:
            response["segments"] = result["segments"]
        
        logger.info(f"✅ Transcription terminée: {len(result['text'])} caractères")
        return JSONResponse(content=response)
    
    except HTTPException:
        raise
    
    except Exception as e:
        logger.error(f"❌ Erreur: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Erreur de transcription: {str(e)}")
    
    finally:
        # Nettoyage du fichier temporaire
        if file_path and file_path.exists():
            try:
                file_path.unlink()
                logger.info(f"🗑️ Fichier temporaire supprimé")
            except Exception as e:
                logger.warning(f"⚠️ Impossible de supprimer {file_path}: {e}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        workers=1  # 1 worker car le modèle est chargé en mémoire
    )