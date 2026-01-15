# 🏭 Industrial Claims Intelligence Platform

A high-performance, production-grade platform for classifying industrial claims using fine-tuned CamemBERT and collecting annotated visual data for the Data Flywheel.

## 🏗️ Architecture

```
industrial-claims-platform/
├── apps/
│   ├── api/              # FastAPI Backend (Python)
│   │   ├── src/
│   │   │   ├── core/     # Config, Model Loaders (Singleton)
│   │   │   ├── schemas/  # Pydantic V2 Models
│   │   │   ├── services/ # Business Logic
│   │   │   ├── routers/  # API Endpoints
│   │   │   └── main.py   # App Entrypoint
│   │   └── model_store/  # CamemBERT model artifacts
│   └── web/              # Next.js Frontend (TypeScript)
│       └── src/
│           ├── components/
│           ├── hooks/
│           ├── lib/
│           └── ...
├── data_lake/            # Local storage for Data Flywheel
│   ├── raw_images/       # Uploaded images
│   └── yolo_labels/      # YOLO format annotations
└── docker-compose.yml    # Container orchestration
```

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Node.js 20+
- Docker & Docker Compose (optional)

### Option 1: Docker Compose (Recommended)

```bash
cd industrial-claims-platform
docker-compose up --build
```

Access:

- **Frontend**: http://localhost:3000
- **API Docs**: http://localhost:8000/docs
- **API Health**: http://localhost:8000/health

### Option 2: Local Development

#### Backend (FastAPI)

```bash
cd apps/api

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the server
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend (Next.js)

```bash
cd apps/web

# Install dependencies
npm install

# Set environment variable
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local

# Run development server
npm run dev
```

## 📡 API Endpoints

### POST /predict

Classify text into industrial categories.

**Request:**

```json
{
  "text": "La machine de production ligne 3 est en panne depuis ce matin"
}
```

**Response:**

```json
{
  "category": "Maintenance",
  "class_id": 0,
  "confidence": 0.98,
  "probabilities": {
    "Maintenance": 0.98,
    "Qualité": 0.01,
    "IT": 0.005,
    ...
  }
}
```

### POST /submit

Submit a claim with image and YOLO annotation.

**Request:** `multipart/form-data`

- `image`: Image file
- `json_data`: JSON string with annotation

**Response:**

```json
{
  "status": "created",
  "message": "Claim submitted successfully",
  "submission_id": "uuid",
  "image_path": "raw_images/uuid.jpg",
  "label_path": "yolo_labels/uuid.txt"
}
```

## 🧠 Classification Categories

| ID  | Category       | Description                   |
| --- | -------------- | ----------------------------- |
| 0   | Maintenance    | Equipment/machine maintenance |
| 1   | Qualité        | Quality control issues        |
| 2   | IT             | Information technology        |
| 3   | Logistique     | Logistics/supply chain        |
| 4   | SAV            | After-sales service           |
| 5   | HSE            | Health, Safety, Environment   |
| 6   | Classification | General classification        |

## 🔧 Configuration

### Environment Variables

#### API (.env)

```env
API_HOST=0.0.0.0
API_PORT=8000
DEBUG=true
MODEL_PATH=model_store
CORS_ORIGINS=["http://localhost:3000"]
```

#### Web (.env.local)

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## 📊 Data Flywheel

Every submission contributes to the training data:

1. User draws bounding box on image
2. YOLO annotation is generated: `<class_id> <x_center> <y_center> <width> <height>`
3. Image saved to `data_lake/raw_images/{uuid}.jpg`
4. Label saved to `data_lake/yolo_labels/{uuid}.txt`

## 🛡️ Technical Features

- **Singleton Model Loading**: CamemBERT loaded once at startup via FastAPI lifespan
- **CUDA/CPU Fallback**: Automatic GPU detection with CPU fallback
- **Async File I/O**: Non-blocking file operations with aiofiles
- **Real-time Classification**: Debounced API calls (500ms) for live predictions
- **Pydantic V2**: Strict type validation for all API models
- **CORS Configuration**: Secure cross-origin resource sharing

## 📄 License

MIT
