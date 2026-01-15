"""
asr_service.py
---------------
Service de transcription audio avec Faster-Whisper optimisé.
Charge le modèle une fois au démarrage et gère la transcription de manière efficiente.
"""

from faster_whisper import WhisperModel
import os
import torch
from pathlib import Path

# ----------------------------
# 🔹 Configuration du modèle
# ----------------------------
MODEL_SIZE = os.getenv("WHISPER_MODEL", "medium")  # tiny/base/small/medium/large-v3
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
COMPUTE_TYPE = "float16" if DEVICE == "cuda" else "int8"

# Configuration optimale selon le device
NUM_WORKERS = 4 if DEVICE == "cpu" else 1
CPU_THREADS = os.cpu_count() or 4

print(f"🔄 Chargement du modèle Whisper ({MODEL_SIZE}) sur {DEVICE}...")
print(f"   Type de calcul: {COMPUTE_TYPE}")

try:
    asr_model = WhisperModel(
        MODEL_SIZE,
        device=DEVICE,
        compute_type=COMPUTE_TYPE,
        cpu_threads=CPU_THREADS,
        num_workers=NUM_WORKERS,
        download_root=os.getenv("WHISPER_CACHE", None)
    )
    print(" Modèle ASR chargé avec succès!")
except Exception as e:
    print(f" Erreur lors du chargement du modèle: {e}")
    raise

# ----------------------------
# 🔹 Fonction de transcription
# ----------------------------
def transcribe_audio(
    file_path: str,
    language: str = None,
    beam_size: int = 5,
    vad_filter: bool = True
) -> dict:
    """
    Transcrit un fichier audio en texte avec détection automatique de langue.
    
    Args:
        file_path: Chemin du fichier audio
        language: Code langue ISO (None = détection auto)
        beam_size: Taille du faisceau (5 = bon compromis vitesse/précision)
        vad_filter: Active la détection de voix (réduit les hallucinations)
    
    Returns:
        dict: {text, language, confidence, duration, segments_count}
    
    Raises:
        FileNotFoundError: Si le fichier n'existe pas
        Exception: Erreurs de transcription
    """
    if not Path(file_path).exists():
        raise FileNotFoundError(f"Fichier audio introuvable: {file_path}")
    
    try:
        # Transcription avec paramètres optimisés
        segments, info = asr_model.transcribe(
            file_path,
            language=language,
            beam_size=beam_size,
            vad_filter=vad_filter,
            vad_parameters=dict(
                threshold=0.5,
                min_speech_duration_ms=250,
                min_silence_duration_ms=100
            ) if vad_filter else None
        )
        
        # Extraction des segments avec timestamps
        transcription_segments = []
        full_text = []
        
        for segment in segments:
            transcription_segments.append({
                "start": round(segment.start, 2),
                "end": round(segment.end, 2),
                "text": segment.text.strip()
            })
            full_text.append(segment.text.strip())
        
        return {
            "text": " ".join(full_text),
            "language": info.language,
            "confidence": round(info.language_probability, 3),
            "duration": round(info.duration, 2),
            "segments_count": len(transcription_segments),
            "segments": transcription_segments
        }
    
    except Exception as e:
        raise Exception(f"Erreur lors de la transcription: {str(e)}")