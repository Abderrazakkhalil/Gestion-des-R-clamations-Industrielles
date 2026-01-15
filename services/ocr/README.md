## OCR Module — README

## Description

Ce dépôt contient un module OCR (Reconnaissance Optique de Caractères) minimal destiné à extraire du texte à partir d'images. Le projet est conçu pour être simple à installer, réutilisable comme bibliothèque Python et extensible pour servir d'API ou d'outil en ligne de commande.

## Hypothèses

- Je pars de l'hypothèse que `main.py` fournit un point d'entrée (CLI ou serveur léger) permettant d'utiliser le module.
- J'assume que `ocr_service.py` contient la logique métier (classe/fonctions) pour exécuter l'OCR et renvoyer le texte extrait.
- Si l'API ou les signatures de fonctions diffèrent, adaptez la section "Utilisation" ci-dessous pour refléter la réalité du code.

## Structure du projet

- `main.py` — point d'entrée de l'application. Peut contenir une interface en ligne de commande ou lancer un petit serveur pour exposer le service OCR.
- `ocr_service.py` — implémentation de la logique OCR (classe ou fonctions réutilisables).
- `requirements.txt` — dépendances Python nécessaires (ex : `pytesseract`, `Pillow`, `Flask` si un serveur est exposé). Installez-les via pip.
- `uploads/` — dossier prévu pour stocker temporairement les images téléchargées. Doit exister et être accessible en écriture.

## Prérequis

- Python 3.8 ou supérieur
- Pip
- (Optionnel) Tesseract OCR installé localement si le projet utilise `pytesseract` :
  - Sous Windows : installer Tesseract et ajouter son dossier `tesseract.exe` au PATH.

## Installation rapide

1. Créez un environnement virtuel et activez-le :

```powershell
python -m venv .venv
; .\.venv\Scripts\Activate.ps1
```

2. Installer les dépendances :

```powershell
pip install -r requirements.txt
```

3. Vérifier que le dossier `uploads/` existe et est inscriptible :

```powershell
if (-not (Test-Path -Path .\uploads)) { New-Item -ItemType Directory -Path .\uploads }
```

## Utilisation

Les exemples ci-dessous montrent deux usages courants : utilisation comme script/CLI et utilisation comme module Python réutilisable.

1. Exécution depuis la ligne de commande (hypothèse CLI dans `main.py`) :

```powershell
# Exemple supposé : traiter une image et afficher le texte extrait
python .\main.py --input .\uploads\scan1.png
```

2. Importer `ocr_service` depuis un autre script (hypothèse d'une classe `OCRService`) :

```python
from ocr_service import OCRService

ocr = OCRService()           # adapter si la signature diffère
text = ocr.extract_text('uploads/scan1.png')
print(text)
```

Remplacez les appels ci-dessus par les fonctions réelles si les noms diffèrent. Si `main.py` démarre un serveur web (ex : Flask), lancez simplement :

```powershell
python .\main.py
```

et consultez la documentation interne ou les routes exposées pour connaître les endpoints (ex: `/upload`).

## Bonnes pratiques

- Ne stockez pas d'images sensibles dans `uploads/` sans chiffrement et sans règles d'accès.
- Nettoyez régulièrement le dossier `uploads/` si les fichiers sont temporaires.
- Ajoutez des tests unitaires pour `ocr_service.py` (cas simple + image vide/texte non reconnu).

## Dépannage

- Erreur liée à Tesseract : assurez-vous que Tesseract est installé et que son exécutable est accessible via la variable d'environnement PATH.
- Problèmes d'encodage : vérifiez que le texte retourné est en UTF-8 et que la sortie est correctement encodée lors de l'écriture.
- Permissions : si l'application n'arrive pas à écrire dans `uploads/`, vérifiez les droits du dossier.

## Contribution

Les contributions sont bienvenues. Avant d'ouvrir une pull request :

1. Ouvrez une issue décrivant la fonctionnalité ou le bug.
2. Ajoutez des tests si vous modifiez la logique du OCR.
3. Respectez le style Python du projet (PEP8) et les conventions existantes.

## Licence

Indiquez ici la licence du projet (par ex. MIT, Apache-2.0). Si vous n'avez pas de préférence, ajoutez un fichier `LICENSE` au projet.

## Auteur & contact

Auteur : (votre nom ou pseudo)

Contact : (email ou lien vers profil Git)

## Remarques finales

Ce README vise à être une base professionnelle que vous pouvez adapter selon la réalité du code. Si vous souhaitez, je peux :

- Inspecter `main.py` et `ocr_service.py` pour remplacer les hypothèses par la documentation exacte et mettre à jour les commandes d'utilisation.
- Ajouter des exemples concrets (curl, Postman) si `main.py` expose une API HTTP.

---

Merci — dites-moi si vous voulez que j'ajuste le contenu (plus technique, plus concis, traduction en anglais, ou ajout d'exemples réels basés sur le code existant).
# OCR Microservice

A production-ready multilingual OCR microservice built with FastAPI and EasyOCR, supporting French, Arabic, and English text extraction with line-by-line reading capabilities.

## Overview

This microservice provides a REST API for extracting text from images containing multiple languages. It features intelligent line detection, right-to-left (RTL) language support, and automatic language detection.

## Architecture

### Components

#### `main.py`
FastAPI application entry point handling HTTP requests and file uploads.

**Key features:**
- RESTful API endpoints for OCR operations
- File validation and temporary storage management
- Error handling and response formatting
- Health check endpoints

**Endpoints:**
- `POST /ocr` - Extract text from uploaded image
- `GET /health` - Service health check
- `GET /` - Service information

#### `ocr_service.py`
Core OCR processing module implementing text extraction logic.

**Key features:**
- Lazy loading of EasyOCR models to optimize memory usage
- Dual-model approach (French/English + Arabic/English)
- Intelligent line grouping based on spatial coordinates
- RTL/LTR text direction detection
- Duplicate elimination using position-based hashing

**Processing pipeline:**
1. Image analysis with both language models
2. Result fusion and deduplication
3. Spatial grouping into text lines
4. Language detection per line
5. Text ordering based on reading direction
6. Confidence calculation

#### `requirements.txt`
Python dependencies with pinned versions for reproducibility.

## Installation

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

**Note:** First run will download EasyOCR models (approximately 150-200 MB).

## Usage

### Starting the service

```bash
# Development mode
python main.py

# Production mode with Gunicorn
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

### API Examples

**Extract text from image:**
```bash
curl -X POST "http://localhost:8000/ocr" \
  -F "file=@document.jpg"
```

**Response format:**
```json
{
  "id": "uuid-string",
  "filename": "document.jpg",
  "text": "Full text with line breaks",
  "lines": ["Line 1", "Line 2", "Line 3"],
  "languages_detected": ["fr", "ar", "en"],
  "confidence": 0.92
}
```

**Health check:**
```bash
curl http://localhost:8000/health
```

## Technical Details

### Language Detection
The service automatically detects languages based on character patterns:
- Arabic: Unicode range U+0600 to U+06FF
- French: Accented characters (é, è, à, ç, etc.)
- English: Default for other Latin characters

### Line Grouping Algorithm
Text elements are grouped into lines using a spatial clustering approach:
1. Calculate vertical center (Y coordinate) for each text box
2. Group elements within configurable threshold (default: 15 pixels)
3. Sort elements horizontally within each line
4. Apply RTL ordering for Arabic-dominant lines

### Duplicate Elimination
Results from multiple OCR passes are merged using position-based deduplication:
- Creates spatial hash keys with 10-pixel tolerance
- Preserves highest-confidence detections
- Maintains reading order

## Configuration

### Adjustable Parameters

**Line threshold** (in `ocr_service.py`):
```python
# Default: 15 pixels
lines = group_text_by_lines(all_results, line_threshold=15)

# For wider spacing: increase value
# For tighter spacing: decrease value
```

**GPU acceleration** (in `ocr_service.py`):
```python
# Enable GPU if available
reader = easyocr.Reader(['fr', 'en'], gpu=True)
```

## Supported Formats

**Image formats:**
- JPEG (.jpg, .jpeg)
- PNG (.png)
- BMP (.bmp)
- TIFF (.tiff, .tif)
- WebP (.webp)

## Performance Considerations

- Model initialization occurs on first request (lazy loading)
- Processing time scales with image size and text density
- GPU acceleration recommended for high-volume deployments
- Temporary files are automatically cleaned up after processing

## Error Handling

The service handles common error scenarios:
- Invalid file formats
- Corrupted images
- OCR processing failures
- File system errors

All errors return appropriate HTTP status codes and descriptive messages.

## Directory Structure

```
ocr_module/
├── main.py              # FastAPI application
├── ocr_service.py       # OCR processing logic
├── requirements.txt     # Python dependencies
├── uploads/             # Temporary file storage
└── README.md           # Documentation
```

## Production Deployment

### Docker Example

```dockerfile
FROM python:3.10-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Environment Variables

```bash
# Optional configuration
UPLOAD_DIR=./uploads
MAX_FILE_SIZE=10485760  # 10MB
```

## License

This project uses EasyOCR, which is licensed under the Apache License 2.0.

## Dependencies

- FastAPI: Web framework
- EasyOCR: OCR engine
- OpenCV: Image processing
- PyTorch: Deep learning backend
- Uvicorn: ASGI server

## Version

Current version: 1.0