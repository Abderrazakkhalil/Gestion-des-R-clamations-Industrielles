# 📖 API Reference - ONNX Classifier

Base URL: `http://127.0.0.1:8000` (default local)

---

## Endpoints

### 1. POST `/classify` - Batch Classification

Classify multiple items at once (recommended for performance).

**Request**:
```json
{
  "items": [
    {
      "title": "Panne serveur",
      "description": "Le serveur NAS ne répond plus depuis ce matin"
    },
    {
      "title": "Machine en panne",
      "description": "Compresseur bloqué, cadence réduite 50%"
    }
  ],
  "temperature": 0.5,
  "return_probas": true
}
```

**Response** (200 OK):
```json
{
  "success": true,
  "count": 2,
  "results": [
    {
      "title": "Panne serveur",
      "description": "Le serveur NAS ne répond plus depuis ce matin",
      "predicted_class": "IT",
      "class_id": 2,
      "confidence": 0.2688,
      "probabilities": {
        "Maintenance": 0.1297,
        "Qualité": 0.1124,
        "IT": 0.2688,
        "Logistique": 0.1205,
        "SAV": 0.1481,
        "HSE": 0.1285,
        "Classification": 0.1611
      }
    },
    {
      "title": "Machine en panne",
      "description": "Compresseur bloqué, cadence réduite 50%",
      "predicted_class": "Maintenance",
      "class_id": 0,
      "confidence": 0.3460,
      "probabilities": { ... }
    }
  ],
  "processing_time_ms": 185.5
}
```

**Parameters**:

| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| `items` | Array | ✅ Yes | - | List of tickets to classify |
| `items[].title` | String | ✅ Yes | - | Ticket title |
| `items[].description` | String | ✅ Yes | - | Ticket description |
| `temperature` | Float | ❌ No | 0.5 | Softmax temperature (0.1-10.0) |
| `return_probas` | Boolean | ❌ No | true | Include probability distribution |

**Limits**:
- Max 1000 items per request
- Title/description max 512 characters each
- Temperature must be between 0.1 and 10.0

**Error Responses**:
- `400 Bad Request`: Invalid parameters or exceeds limits
- `503 Service Unavailable`: Classifier not loaded

---

### 2. POST `/classify/single` - Single Classification

Classify a single item (convenience endpoint).

**Request**:
```bash
curl -X POST "http://127.0.0.1:8000/classify/single" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Panne serveur",
    "description": "Le serveur NAS ne répond plus",
    "temperature": 0.5
  }'
```

**Request Body**:
```json
{
  "title": "Panne serveur",
  "description": "Le serveur NAS ne répond plus",
  "temperature": 0.5
}
```

**Response** (200 OK):
```json
{
  "title": "Panne serveur",
  "description": "Le serveur NAS ne répond plus",
  "predicted_class": "IT",
  "class_id": 2,
  "confidence": 0.2688,
  "probabilities": {
    "Maintenance": 0.1297,
    "Qualité": 0.1124,
    "IT": 0.2688,
    "Logistique": 0.1205,
    "SAV": 0.1481,
    "HSE": 0.1285,
    "Classification": 0.1611
  }
}
```

**Parameters**:

| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| `title` | String | ✅ Yes | - | Ticket title |
| `description` | String | ✅ Yes | - | Ticket description |
| `temperature` | Float | ❌ No | 0.5 | Softmax temperature |

---

### 3. GET `/health` - Health Check

Check if the API is running and classifier is loaded.

**Request**:
```bash
curl http://127.0.0.1:8000/health
```

**Response** (200 OK):
```json
{
  "status": "healthy",
  "classifier": "loaded"
}
```

**Status Values**:
- `status`: "healthy" (always if API is running)
- `classifier`: "loaded" or "not loaded"

---

### 4. GET `/info` - Model Information

Get model configuration and class list.

**Request**:
```bash
curl http://127.0.0.1:8000/info
```

**Response** (200 OK):
```json
{
  "model_path": "saved_model/camembert_reclam",
  "classes": [
    "Maintenance",
    "Qualité",
    "IT",
    "Logistique",
    "SAV",
    "HSE",
    "Classification"
  ],
  "max_length": 256,
  "engine": "ONNX Runtime"
}
```

---

### 5. GET `/` - API Root

Get API information and available endpoints.

**Request**:
```bash
curl http://127.0.0.1:8000/
```

**Response**:
```json
{
  "name": "Classificateur Réclamations ONNX",
  "version": "1.0.0",
  "endpoints": {
    "health": "/health",
    "info": "/info",
    "classify_batch": "/classify (POST)",
    "classify_single": "/classify/single (POST)",
    "docs": "/docs"
  }
}
```

---

## Response Codes

| Code | Meaning | Description |
|------|---------|-------------|
| 200 | OK | Request successful |
| 400 | Bad Request | Invalid parameters or validation error |
| 422 | Unprocessable Entity | Malformed JSON or type mismatch |
| 503 | Service Unavailable | Classifier not loaded |
| 500 | Internal Error | Server error (check logs) |

---

## Temperature Parameter Guide

The `temperature` parameter controls prediction confidence:

```
Temperature = logits / temperature, then softmax
```

| Value | Effect | Probability Distribution | Use Case |
|-------|--------|-------------------------|----------|
| 0.1 | Extremely sharp | Very peaked, high confidence | Only use if certain |
| **0.5** | **Sharp** | **Clear winner** | **Recommended for production** |
| 1.0 | Normal | Original model | Default, balanced |
| 2.0 | Smooth | More uniform | When uncertainty is important |
| 5.0 | Very smooth | Nearly flat | Rejection sampling |

**Example with different temperatures**:

```python
# Same input, different temperatures
item = {"title": "Panne serveur", "description": "NAS ne répond plus"}

# temperature=0.5 (confident)
# IT: 0.45, Classification: 0.15, Others: 0.40

# temperature=1.0 (balanced)
# IT: 0.27, Classification: 0.16, Others: 0.57

# temperature=2.0 (uncertain)
# IT: 0.19, Classification: 0.17, Others: 0.64
```

---

## Error Handling

### Example Error Responses

**Missing required field**:
```bash
curl -X POST "http://127.0.0.1:8000/classify" \
  -H "Content-Type: application/json" \
  -d '{"items": [{"title": "Test"}]}'
```

Response (422):
```json
{
  "detail": [
    {
      "type": "missing",
      "loc": ["body", "items", 0, "description"],
      "msg": "Field required"
    }
  ]
}
```

**Invalid temperature**:
```bash
curl -X POST "http://127.0.0.1:8000/classify" \
  -H "Content-Type: application/json" \
  -d '{
    "items": [{"title": "Test", "description": "Test"}],
    "temperature": 50.0
  }'
```

Response (400):
```json
{
  "detail": "Temperature must be between 0.1 and 10.0"
}
```

**Too many items**:
```bash
curl -X POST "http://127.0.0.1:8000/classify" \
  -H "Content-Type: application/json" \
  -d '{
    "items": [{"title": "Test", "description": "Test"}],
    "count": 2000
  }'
```

Response (400):
```json
{
  "detail": "Maximum 1000 items per request"
}
```

---

## Code Examples

### Python with Requests
```python
import requests

# Single prediction
response = requests.post(
    "http://127.0.0.1:8000/classify/single",
    json={
        "title": "Panne serveur",
        "description": "NAS ne répond plus",
        "temperature": 0.5
    }
)
result = response.json()
print(f"Class: {result['predicted_class']}")
print(f"Confidence: {result['confidence']:.2%}")

# Batch prediction
batch = {
    "items": [
        {"title": "Panne serveur", "description": "NAS ne répond plus"},
        {"title": "Machine en panne", "description": "Compresseur bloqué"}
    ],
    "temperature": 0.5,
    "return_probas": True
}
response = requests.post("http://127.0.0.1:8000/classify", json=batch)
results = response.json()
for r in results['results']:
    print(f"{r['predicted_class']}: {r['confidence']:.2%}")
```

### JavaScript/Node.js
```javascript
// Single prediction
const response = await fetch('http://127.0.0.1:8000/classify/single', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({
    title: "Panne serveur",
    description: "NAS ne répond plus",
    temperature: 0.5
  })
});
const result = await response.json();
console.log(`Class: ${result.predicted_class}`);
console.log(`Confidence: ${(result.confidence * 100).toFixed(1)}%`);
```

### cURL Examples
```bash
# Health check
curl http://127.0.0.1:8000/health | jq

# Model info
curl http://127.0.0.1:8000/info | jq

# Single prediction
curl -X POST "http://127.0.0.1:8000/classify/single" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Panne serveur",
    "description": "NAS ne répond plus",
    "temperature": 0.5
  }' | jq

# Batch from file
curl -X POST "http://127.0.0.1:8000/classify" \
  -H "Content-Type: application/json" \
  -d @batch.json | jq '.results[] | {class: .predicted_class, confidence: .confidence}'
```

### Java
```java
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import org.json.JSONObject;

HttpClient client = HttpClient.newHttpClient();

JSONObject body = new JSONObject()
    .put("title", "Panne serveur")
    .put("description", "NAS ne répond plus")
    .put("temperature", 0.5);

HttpRequest request = HttpRequest.newBuilder()
    .uri(URI.create("http://127.0.0.1:8000/classify/single"))
    .header("Content-Type", "application/json")
    .POST(HttpRequest.BodyPublishers.ofString(body.toString()))
    .build();

HttpResponse<String> response = client.send(request, 
    HttpResponse.BodyHandlers.ofString());
System.out.println(response.body());
```

---

## Performance Tips

### Batch Requests
✅ **Faster**: Use `/classify` with multiple items
❌ **Slower**: Multiple `/classify/single` calls

```python
# ❌ Slow - 10 individual requests
for item in items:
    requests.post("/classify/single", json=item)

# ✅ Fast - 1 batch request
requests.post("/classify", json={"items": items})
```

### Temperature Caching
```python
# Cache predictions with different temperatures
results_confident = requests.post("/classify", json={...,"temperature": 0.5})
results_uncertain = requests.post("/classify", json={...,"temperature": 2.0})
```

### Connection Pooling
```python
import requests
session = requests.Session()
# Reuse connection for multiple requests
for batch in batches:
    session.post("/classify", json=batch)
```

---

## Monitoring

### Response Time Tracking
```python
import requests
import time

start = time.time()
response = requests.post("/classify", json=payload)
latency_ms = (time.time() - start) * 1000
processing_ms = response.json()['processing_time_ms']
network_ms = latency_ms - processing_ms
```

### Error Rate Monitoring
```python
successful = 0
failed = 0
for batch in batches:
    try:
        response = requests.post("/classify", json=batch)
        if response.status_code == 200:
            successful += len(response.json()['results'])
        else:
            failed += 1
    except:
        failed += 1
```

---

## API Documentation (Interactive)

Visit: **http://127.0.0.1:8000/docs**

This gives you:
- 📝 Full endpoint documentation
- 🧪 Interactive "Try it out" feature
- 📊 Request/response schemas
- 🔍 Parameter descriptions

---

## FAQ

**Q: What's the difference between `/classify` and `/classify/single`?**  
A: `/classify` is for batch requests (faster, recommended). `/classify/single` is for single items (convenience).

**Q: What temperature should I use?**  
A: Use `0.5` by default. Adjust based on your confidence requirements.

**Q: Can I use the API from a different machine?**  
A: Yes. Change `host="0.0.0.0"` in `app.py` to allow remote connections.

**Q: What's the maximum response time?**  
A: Single item: ~150ms. Batch of 32: ~200ms. Depends on hardware.

**Q: Can I run multiple API instances for load balancing?**  
A: Yes. Use a load balancer (Nginx, HAProxy) in front of multiple instances.

