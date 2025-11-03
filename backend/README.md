# Ayvlo Backend

Backend services and API for the Ayvlo autonomous data intelligence platform.

## Structure

```
backend/
├── api/                 # FastAPI REST API
│   ├── main.py         # Main FastAPI app
│   └── routes/         # API route handlers
├── services/           # Backend services
│   ├── anomaly_detection/
│   ├── causal_inference/
│   ├── autonomous_action/
│   ├── nl2sql/
│   ├── learning/
│   ├── streaming/
│   └── batch/
├── utils/              # Shared utilities
└── config/             # Configuration
```

## Running the Backend

```bash
# Install dependencies
pip install -r requirements.txt

# Run API server
cd backend
python -m backend.api.main

# Or using uvicorn directly
uvicorn backend.api.main:app --reload --port 8000
```

## API Endpoints

- `GET /health` - Health check
- `POST /api/v1/anomalies/detect` - Detect anomalies
- `POST /api/v1/causal/explain` - Explain anomaly with causal inference
- `POST /api/v1/actions/execute` - Execute autonomous action
- `POST /api/v1/nl2sql/query` - Natural language to SQL
- `POST /api/v1/feedback/submit` - Submit feedback

## Environment Variables

See `.env.example` for required configuration.

