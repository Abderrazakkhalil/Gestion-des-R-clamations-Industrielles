# 🚀 Production Deployment Guide - ONNX/PyTorch

## Overview

Your model is ready for production deployment. Choose between:

1. **PyTorch Production Wrapper** (Recommended for most applications)

   - Stable, well-tested
   - Batch processing with caching
   - No compatibility issues
   - Performance: ~1.3 items/sec (CPU), ~10-50 items/sec (GPU)

2. **FastAPI REST API** (For microservices/web applications)

   - HTTP endpoints for classification
   - Batch and single predictions
   - Swagger documentation
   - Performance: Same as above + HTTP overhead

3. **ONNX Runtime** (Fastest, but environment issues)
   - Hardware acceleration
   - Smaller model size
   - Status: Environment conflicts (workaround available)

---

## Option 1: PyTorch Production Wrapper ⭐ RECOMMENDED

### Quick Start

```python
from inference_production import ReclamationClassifierProduction

# Initialize (models are cached after first load)
classifier = ReclamationClassifierProduction()

# Single prediction
result = classifier.predict_single(
    title="Panne serveur",
    description="NAS ne répond plus",
    temperature=0.5
)
print(result['predicted_class'])  # → "IT"
print(result['confidence'])        # → 0.2372

# Batch processing (faster)
items = [
    {"title": "Panne", "description": "Serveur..."},
    {"title": "Machine en panne", "description": "Compresseur..."},
    ...
]
results = classifier.predict_batch(items, temperature=0.5)

# Process file
results, summary = classifier.predict_from_file(
    'input.jsonl',
    output_file='output.jsonl',
    temperature=0.5
)
print(f"Processed {summary['total_items']} items")
print(f"Throughput: {summary['throughput']} items/sec")
```

### Benchmark Results

```
100 items on CPU:
- Total time: 78.8 seconds
- Throughput: 1.3 items/sec
- Per-item: ~788ms

Estimate on GPU (10-50x faster):
- Per-item: ~16-79ms
- Throughput: 13-60 items/sec
```

### CLI Usage

```bash
# Quick test
python inference_production.py --test
# Output:
# Classe: IT
# Confiance: 23.72%
# Temps: 3305.11ms

# Benchmark 100 items
python inference_production.py --benchmark
# Output:
# Total: 78811.6ms
# Throughput: 1.3 items/sec
```

### Integration Example (Flask)

```python
from flask import Flask, request, jsonify
from inference_production import ReclamationClassifierProduction

app = Flask(__name__)
classifier = ReclamationClassifierProduction()

@app.route('/classify', methods=['POST'])
def classify():
    data = request.json
    result = classifier.predict_single(
        title=data['title'],
        description=data['description'],
        temperature=data.get('temperature', 0.5)
    )
    return jsonify(result)

@app.route('/classify_batch', methods=['POST'])
def classify_batch():
    items = request.json['items']
    results = classifier.predict_batch(items)
    return jsonify({"results": results})

if __name__ == '__main__':
    app.run(port=5000)
```

---

## Option 2: FastAPI REST API

### Start Server

```bash
pip install fastapi uvicorn
python api_classifier.py
```

Server runs on: `http://127.0.0.1:8000`

### API Endpoints

#### Health Check

```bash
curl http://127.0.0.1:8000/health
# {"status":"healthy","model":"CamemBERT Classification","device":"cpu"}
```

#### List Classes

```bash
curl http://127.0.0.1:8000/classes
# {"classes":["Maintenance","IT",...], "num_classes":7}
```

#### Single Classification

```bash
curl -X POST http://127.0.0.1:8000/classify \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Panne serveur",
    "description": "NAS ne répond plus",
    "temperature": 0.5
  }'

# Response:
# {
#   "title": "Panne serveur",
#   "description": "NAS ne répond plus",
#   "predicted_class": "IT",
#   "class_id": 2,
#   "confidence": 0.2372,
#   "probabilities": {
#     "IT": 0.2372,
#     "Classification": 0.1611,
#     ...
#   }
# }
```

#### Batch Classification

```bash
curl -X POST http://127.0.0.1:8000/classify_batch \
  -H "Content-Type: application/json" \
  -d '{
    "items": [
      {"title": "Panne serveur", "description": "NAS...", "temperature": 0.5},
      {"title": "Machine en panne", "description": "Compresseur...", "temperature": 0.5}
    ]
  }'

# Response:
# {
#   "total": 2,
#   "processing_time_ms": 1563.45,
#   "throughput": 1.3,
#   "results": [...]
# }
```

#### Interactive Docs

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

---

## Option 3: ONNX Runtime (Advanced)

### Export to ONNX

```bash
python export_model.py --model_path saved_model/camembert_reclam --format onnx
# Output: saved_model/camembert_reclam/model.onnx (422 MB)
```

### Use ONNX Inference

```python
from inference_onnx import ONNXReclamationClassifier

classifier = ONNXReclamationClassifier(use_gpu=False)
result = classifier.predict_single(
    title="Panne serveur",
    description="NAS ne répond plus",
    temperature=0.5
)
```

**Status**: Environment has protobuf conflicts. Use PyTorch wrapper as workaround.

---

## Performance Optimization Tips

### For CPU Inference

1. Use batch processing (32-64 items per batch)
2. Enable PyTorch's compile mode (Python 3.10+):
   ```python
   model = torch.compile(model)
   ```
3. Use quantization (int8) for smaller model size

### For GPU Inference

1. Ensure `torch` is built for your GPU (cuda_version matches)
2. Batch size: 64-128 items
3. Mix precision (fp16) for 2x speedup:
   ```python
   with torch.autocast(device_type=device, dtype=torch.float16):
       outputs = model(**inputs)
   ```

### For Production Servers

1. **Docker** (recommended)

   ```dockerfile
   FROM python:3.11
   WORKDIR /app
   COPY . .
   RUN pip install -r requirements.txt
   EXPOSE 8000
   CMD ["python", "api_classifier.py"]
   ```

2. **Load Balancing**

   - Use gunicorn/uvicorn with multiple workers
   - Route requests to multiple classifier instances

3. **Caching**
   - Enable model caching (done by default in production wrapper)
   - Cache tokenizer outputs if possible

---

## Deployment Checklist

- [ ] Choose deployment option (recommend PyTorch wrapper)
- [ ] Test inference locally
- [ ] Benchmark performance
- [ ] Set up monitoring (response times, errors)
- [ ] Configure temperature scaling (recommend 0.5)
- [ ] Plan for model updates (version management)
- [ ] Document API contracts
- [ ] Set up logging
- [ ] Configure backup/failover

---

## Troubleshooting

### Slow inference (< 1 item/sec)

- **Cause**: CPU-only inference
- **Solution**: Enable GPU or increase batch size

### Out of memory

- **Cause**: Batch size too large
- **Solution**: Reduce batch size (32 → 16 → 8)

### Import errors

- **Cause**: Protobuf/TensorFlow conflicts
- **Solution**: Use `inference_production.py` (no TensorFlow dependency)

### High latency on first request

- **Cause**: Model loading
- **Solution**: Use model caching (enabled by default)

---

## File Reference

- **`inference_production.py`**: Production-ready PyTorch wrapper ✅
- **`api_classifier.py`**: FastAPI REST server
- **`inference_onnx.py`**: ONNX Runtime wrapper
- **`export_model.py`**: Export to ONNX format
- **`inference.py`**: Original PyTorch inference (for comparison)

---

## Next Steps

1. **Choose your deployment**: PyTorch wrapper (recommended)
2. **Test locally**:
   ```bash
   python inference_production.py --test
   python inference_production.py --benchmark
   ```
3. **Integrate into your app**: Copy `inference_production.py` and import
4. **Monitor in production**: Track latency, errors, accuracy

---

## Support & Monitoring

Monitor these metrics in production:

- **Inference latency**: Target < 1000ms per item
- **Throughput**: Target > 1 item/sec on CPU
- **Accuracy**: Track misclassifications
- **Cache hit rate**: Model cache should be 100% after first load

---

For GPU deployment (10-50x faster), ensure CUDA-compatible PyTorch:

```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```
