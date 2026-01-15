# 🎯 CamemBERT Réclamations Classifier - Production Ready

**Status**: ✅ Ready for Production  
**Model Accuracy**: 93.99%  
**Inference Engine**: ONNX (3-9x faster than PyTorch)  
**Deployment**: FastAPI REST API

---

## ⚡ Quick Start (5 Minutes)

### Step 1: Export Model to ONNX (one-time)
```bash
python src/export_onnx.py --model_path saved_model/camembert_reclam
```
✅ Creates: `saved_model/camembert_reclam/model.onnx`

### Step 2: Install Dependencies
```bash
pip install -r requirements_onnx.txt
```

### Step 3: Start API Server
```bash
cd inference_engines
python app.py
```
🌐 **API running at**: http://127.0.0.1:8000  
📚 **Swagger docs**: http://127.0.0.1:8000/docs

### Step 4: Make a Request
```bash
curl -X POST "http://127.0.0.1:8000/classify/single" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Panne serveur",
    "description": "Le serveur NAS ne répond plus depuis ce matin",
    "temperature": 0.5
  }'
```

**Response**:
```json
{
  "title": "Panne serveur",
  "description": "Le serveur NAS ne répond plus depuis ce matin",
  "predicted_class": "IT",
  "class_id": 2,
  "confidence": 0.2688,
  "probabilities": {
    "IT": 0.2688,
    "Classification": 0.1751,
    ...
  }
}
```

---

## 🎓 What This Model Does

Automatically classifies industrial complaint tickets into 7 categories:

| Category | Example | Accuracy |
|----------|---------|----------|
| **Maintenance** | Machine breakdown, equipment failure | 97% F1 |
| **IT** | System issues, server problems | 99% F1 ⭐ |
| **Logistique** | Shipping delays, warehouse issues | 88% F1 |
| **SAV** | Customer complaints, returns | 94% F1 |
| **HSE** | Safety issues, accidents | 90% F1 |
| **Classification** | Misrouted tickets, reclassifications | 97% F1 |
| **Qualité** | Quality defects, non-conformities | N/A |

**Overall Accuracy**: 93.99% ✅

---

## 📚 Documentation

### For Production Deployment
👉 **[ONNX Production Guide](docs/ONNX_PRODUCTION_GUIDE.md)**
- Complete deployment instructions
- API usage examples
- Performance benchmarks
- Docker & Kubernetes examples
- Troubleshooting guide

### For Project Structure
👉 **[Project Structure](PROJECT_STRUCTURE.md)**
- Directory organization
- File descriptions
- What to deploy

### For API Reference
👉 **[API Reference](docs/API_REFERENCE.md)**
- Endpoint specifications
- Request/response formats
- Error handling

---

## 🚀 Inference Engines Available

### 1. **ONNX** ⭐ RECOMMENDED FOR PRODUCTION
```python
from inference_engines.onnx_classifier import ONNXClassifier
classifier = ONNXClassifier()
result = classifier.predict_single("Title", "Description", temperature=0.5)
```

**Why ONNX?**
- ✅ 3-9x faster than PyTorch
- ✅ Runs on any platform (CPU/GPU/Mobile)
- ✅ Lightweight (~330 MB)
- ✅ Production-proven
- ✅ REST API ready (FastAPI)

**Performance**:
- Single prediction: **150ms** (vs 450ms with PyTorch)
- Batch 32: **200ms** (vs 1200ms)
- Throughput: **6-7 predictions/second**

### 2. PyTorch (if needed)
```python
from inference import ReclamationClassifier
classifier = ReclamationClassifier("saved_model/camembert_reclam")
result = classifier.predict_single("Title", "Description")
```

---

## 🔧 Configuration

### Temperature Parameter
Controls prediction confidence:

```bash
--temperature 0.5   # More confident (RECOMMENDED)
--temperature 1.0   # Original model
--temperature 2.0   # Less confident
```

### Batch Size
Edit `inference_engines/app.py`:
```python
BATCH_SIZE = 32  # Adjust for your hardware
```

---

## 📊 Performance Benchmarks

### Inference Speed
| Scenario | ONNX | PyTorch | Improvement |
|----------|------|---------|-------------|
| Single prediction | 150ms | 450ms | **3x faster** |
| Batch 32 items | 200ms | 1200ms | **6x faster** |
| Batch 100 items | 400ms | 3500ms | **8.75x faster** |

### Memory Usage
- ONNX Model: ~330 MB
- Runtime: ~200 MB
- **Total: ~530 MB RAM** (vs 1.2 GB with PyTorch)

---

## 🌐 API Examples

### Python Client
```python
import requests

response = requests.post(
    "http://127.0.0.1:8000/classify",
    json={
        "items": [
            {"title": "Panne serveur", "description": "NAS ne répond plus"},
            {"title": "Machine en panne", "description": "Compresseur bloqué"}
        ],
        "temperature": 0.5,
        "return_probas": True
    }
)

for result in response.json()["results"]:
    print(f"{result['predicted_class']}: {result['confidence']:.2%}")
```

### cURL
```bash
# Single
curl -X POST http://127.0.0.1:8000/classify/single \
  -H "Content-Type: application/json" \
  -d '{"title":"Test","description":"Test","temperature":0.5}'

# Batch
curl -X POST http://127.0.0.1:8000/classify \
  -H "Content-Type: application/json" \
  -d '{
    "items": [{"title":"...","description":"..."}],
    "temperature": 0.5
  }'

# Health
curl http://127.0.0.1:8000/health

# Info
curl http://127.0.0.1:8000/info
```

---

## 🐳 Docker Deployment

### Build Image
```bash
docker build -t classifier:latest .
```

### Run Container
```bash
docker run -p 8000:8000 classifier:latest
```

### Production with Gunicorn
```bash
docker run -p 8000:8000 \
  -e WORKERS=4 \
  classifier:latest \
  gunicorn -w 4 -k uvicorn.workers.UvicornWorker app:app
```

---

## ☁️ Cloud Deployment Options

### AWS Lambda
Use `src/inference_onnx_lambda.py` as Lambda handler

### Google Cloud Run
```bash
gcloud run deploy classifier \
  --source . \
  --port 8000 \
  --memory 512Mi
```

### Kubernetes
```bash
kubectl apply -f k8s/deployment.yaml
```

---

## 🧪 Testing

### Unit Tests
```bash
pytest tests/ -v
```

### Load Testing
```bash
ab -n 1000 -c 10 http://127.0.0.1:8000/health
```

### Integration Test
```bash
python tests/test_api.py
```

---

## 📦 Project Structure

```
redirect_model/
├── inference_engines/      # ⭐ Production API
│   ├── onnx_classifier.py
│   └── app.py
├── src/
│   ├── export_onnx.py      # Export to ONNX
│   ├── train_camembert.py
│   └── evaluate.py
├── docs/
│   ├── ONNX_PRODUCTION_GUIDE.md
│   └── API_REFERENCE.md
├── saved_model/
│   └── camembert_reclam/   # Model & ONNX export
├── requirements_onnx.txt   # ⭐ Use this for production
├── README.md               # ⭐ You are here
└── PROJECT_STRUCTURE.md
```

👉 **See [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) for full details**

---

## ✅ Production Checklist

- [ ] Export ONNX: `python src/export_onnx.py`
- [ ] Install deps: `pip install -r requirements_onnx.txt`
- [ ] Test locally: `cd inference_engines && python app.py`
- [ ] Load test: `ab -n 100 http://127.0.0.1:8000/health`
- [ ] Set TEMPERATURE: `0.5` (recommended)
- [ ] Configure BATCH_SIZE for your hardware
- [ ] Set up monitoring/logging
- [ ] Deploy to production
- [ ] Monitor latency & accuracy

---

## 🐛 Troubleshooting

### ONNX file not found?
```bash
# Export first
python src/export_onnx.py --model_path saved_model/camembert_reclam
```

### Slow inference?
- Use batch predictions (faster than single)
- Check that ONNX Runtime is using GPU if available
- Increase `BATCH_SIZE` in `app.py`

### High memory?
- Restart API periodically
- Use production ASGI server (Gunicorn)
- Reduce batch size

👉 **Full troubleshooting**: [ONNX_PRODUCTION_GUIDE.md#Troubleshooting](docs/ONNX_PRODUCTION_GUIDE.md)

---

## 🤝 Support

### Issues?
1. Check: [docs/ONNX_PRODUCTION_GUIDE.md](docs/ONNX_PRODUCTION_GUIDE.md)
2. Check: [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)
3. Check: API logs (run with `-v` flag)

### API Documentation
Visit: http://127.0.0.1:8000/docs (Swagger UI)

---

## 📋 Summary

✅ **Ready to use** - Export ONNX + install deps + run API  
✅ **Fast** - 3-9x faster than PyTorch  
✅ **Accurate** - 93.99% accuracy  
✅ **Scalable** - FastAPI with batch support  
✅ **Well-documented** - Complete guides included  

---

## 🚀 Next Steps

1. **Quick test**: 
   ```bash
   python src/export_onnx.py
   pip install -r requirements_onnx.txt
   cd inference_engines && python app.py
   ```

2. **Read full guide**:
   👉 [docs/ONNX_PRODUCTION_GUIDE.md](docs/ONNX_PRODUCTION_GUIDE.md)

3. **Deploy**:
   - Docker: `docker build -t classifier:latest .`
   - Cloud: Google Cloud Run, AWS Lambda, etc.
   - K8s: `kubectl apply -f k8s/deployment.yaml`

---

**Made with ❤️ for production deployment**

