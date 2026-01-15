# ASR Microservice

Production-ready REST API for audio-to-text transcription powered by Faster-Whisper.

## Overview

This microservice provides a FastAPI-based HTTP interface for automatic speech recognition. It loads the Whisper model once at startup and handles concurrent transcription requests efficiently.

## Prerequisites

- Python 3.9 or higher
- Minimum 4 GB RAM (8 GB recommended for medium model)
- Optional: NVIDIA GPU with CUDA support for hardware acceleration

## Project Structure

```
asr_local/
├── main.py              # FastAPI application and HTTP endpoints
├── asr_service.py       # Whisper model initialization and transcription logic
├── requirements.txt     # Python dependencies
├── uploads/            # Temporary storage for uploaded audio files (auto-cleaned)
└── README.md           # Documentation
```

## Installation

### Standard Installation (CPU)

```bash
cd asr_local
pip install -r requirements.txt
```

### GPU Installation (NVIDIA CUDA)

For better performance with NVIDIA GPUs:

```bash
# Install PyTorch with CUDA support first
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu121

# Then install other dependencies
pip install fastapi==0.109.0 uvicorn[standard]==0.27.0 python-multipart==0.0.6 aiofiles==23.2.1 faster-whisper==1.0.3
```

### Windows-Specific Issues

If you encounter build errors with the `av` package on Windows, use one of these solutions:

**Option 1: Install pre-built wheel (Recommended)**
```bash
pip install av --only-binary :all:
pip install -r requirements.txt
```

**Option 2: Install Visual C++ Build Tools**
Download and install from: https://visualstudio.microsoft.com/visual-cpp-build-tools/

**Option 3: Use conda**
```bash
conda install -c conda-forge av pytorch
pip install -r requirements.txt --no-deps
```

## Configuration

The service can be configured through environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `WHISPER_MODEL` | Model size: tiny, base, small, medium, large-v3 | `medium` |
| `WHISPER_CACHE` | Directory for caching downloaded models | System default |

Example:

```bash
export WHISPER_MODEL=small
export WHISPER_CACHE=/var/cache/whisper
```

## Usage

### Starting the Server

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

For development with auto-reload:

```bash
uvicorn main:app --reload
```

The service will be available at `http://localhost:8000`. Interactive API documentation is accessible at `http://localhost:8000/docs`.

### API Endpoints

#### POST /asr

Transcribes an audio file to text.

**Parameters:**

- `file` (required): Audio file (formats: wav, mp3, m4a, ogg, flac, webm)
- `language` (optional): ISO language code (e.g., 'fr', 'en'). Auto-detected if not specified
- `beam_size` (optional, 1-10): Transcription quality/speed trade-off. Default: 5
- `vad_filter` (optional): Enable voice activity detection. Default: true
- `include_segments` (optional): Include timestamped segments in response. Default: false

**Request Example:**

```bash
curl -X POST "http://localhost:8000/asr" \
  -F "file=@audio.mp3" \
  -F "language=fr" \
  -F "beam_size=5"
```

**Response Format:**

```json
{
  "id": "unique-request-id",
  "text": "Transcribed text content",
  "language": "fr",
  "confidence": 0.987,
  "duration": 12.45,
  "segments_count": 3,
  "segments": [
    {
      "start": 0.0,
      "end": 4.5,
      "text": "First segment text"
    }
  ]
}
```

#### GET /health

Health check endpoint for monitoring.

**Response:**

```json
{
  "status": "healthy"
}
```

## Model Performance

Performance benchmarks for different Whisper models:

| Model    | Size    | RAM Required | Relative Speed | Accuracy |
|----------|---------|--------------|----------------|----------|
| tiny     | 39 MB   | ~1 GB        | 32x            | Basic    |
| base     | 74 MB   | ~1 GB        | 16x            | Good     |
| small    | 244 MB  | ~2 GB        | 6x             | Better   |
| medium   | 769 MB  | ~5 GB        | 2x             | High     |
| large-v3 | 1.5 GB  | ~10 GB       | 1x             | Highest  |

Speed is relative to real-time audio duration. Memory usage varies with batch size and audio length.

## Docker Deployment

### Dockerfile

```dockerfile
FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
```

### Build and Run

```bash
docker build -t asr-service .
docker run -p 8000:8000 -e WHISPER_MODEL=medium asr-service
```

For GPU support:

```bash
docker run --gpus all -p 8000:8000 asr-service
```

## Architecture Details

### asr_service.py

Core transcription module that:

- Initializes the Whisper model once at startup
- Automatically detects and utilizes available GPU hardware
- Implements Voice Activity Detection (VAD) to reduce transcription artifacts
- Configures optimal compute type based on hardware (float16 for GPU, int8 for CPU)
- Returns detailed transcription results including language detection and confidence scores

### main.py

FastAPI application that:

- Provides RESTful HTTP endpoints for transcription requests
- Validates uploaded files (format, size limits)
- Handles asynchronous file I/O for improved throughput
- Implements automatic cleanup of temporary files
- Includes CORS middleware for cross-origin requests
- Provides comprehensive error handling and logging
- Supports concurrent requests with proper resource management

## Error Handling

The API returns standard HTTP status codes:

- `200`: Successful transcription
- `400`: Invalid file format or parameters
- `413`: File size exceeds limit (100 MB)
- `500`: Internal server error

All error responses include descriptive messages in JSON format.

## Performance Optimization

Key optimizations implemented:

- Asynchronous file operations prevent blocking
- VAD filtering reduces processing time by skipping silence
- Single model instance shared across requests
- Automatic memory management and cleanup
- Configurable beam size for speed/accuracy trade-off

## Limitations

- Maximum file size: 100 MB
- Supported formats: WAV, MP3, M4A, OGG, FLAC, WEBM
- Single worker recommended due to model memory requirements
- GPU memory requirements vary with model size

## License

MIT License

## Support

For issues, questions, or contributions, please refer to the project repository.