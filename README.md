# Initial commit

# Ayvlo - Autonomous Data Intelligence Platform

A comprehensive autonomous data intelligence platform with real-time anomaly detection, causal inference, autonomous actions, and natural language querying.

## Architecture

```
┌─────────────────────────────────────────┐
│              Frontend (React)            │
│         http://localhost:5173            │
└─────────────────┬───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│           Backend API (FastAPI)         │
│         http://localhost:8000            │
└─────────────────┬───────────────────────┘
                  │
        ┌─────────┴─────────┐
        │                   │
        ▼                   ▼
┌───────────────┐   ┌───────────────┐
│   Services    │   │   Streaming   │
│               │   │   (Kafka)     │
└───────────────┘   └───────────────┘
```

## Project Structure

```
Beta/
├── backend/
│   ├── api/              # FastAPI REST API
│   ├── services/          # Backend services
│   ├── utils/             # Shared utilities
│   └── config/            # Configuration
├── frontend/              # React frontend
│   ├── src/
│   │   ├── pages/         # Page components
│   │   └── components/    # Reusable components
│   └── package.json
├── docker-compose.yml     # Infrastructure services
├── requirements.txt       # Python dependencies
└── README.md
```

## Quick Start

### 1. Start Infrastructure

```bash
docker-compose up -d
```

This starts:
- Kafka/Redpanda
- Schema Registry
- PostgreSQL
- Redis

### 2. Start Backend

```bash
# Install dependencies
pip install -r requirements.txt

# Run backend API
cd backend
uvicorn backend.api.main:app --reload --port 8000
```

Backend API available at: `http://localhost:8000`

### 3. Start Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend available at: `http://localhost:5173`

## Core Services

### 1. Data Ingestion Layer (`backend/services/streaming/`)
- Real-time streaming (Kafka/Redpanda)
- Batch processing (Airflow, dbt, DuckDB)
- Webhook listeners
- CDC handlers

### 2. Anomaly Detection (`backend/services/anomaly_detection/`)
- Multi-model ensemble
- Confidence scoring
- Severity classification
- Performance optimized

### 3. Causal Inference (`backend/services/causal_inference/`)
- Multiple causal methods (DID, PSM, IV, Granger, PC Algorithm)
- Causal graph discovery
- Counterfactual analysis
- Human-readable explanations

### 4. Autonomous Action Engine (`backend/services/autonomous_action/`)
- Payment recovery
- Churn prevention
- Campaign optimization
- Alert escalation

### 5. NL2SQL (`backend/services/nl2sql/`)
- Natural language to SQL
- Schema grounding
- Query optimization
- Result caching

### 6. Learning & Feedback Loop (`backend/services/learning/`)
- Feedback collection
- Model retraining
- A/B testing
- Gradual rollout

## API Documentation

Once the backend is running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Environment Configuration

Copy `.env.example` to `.env` and configure:

```bash
# Backend
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
OPENAI_API_KEY=your_key
ANTHROPIC_API_KEY=your_key

# Frontend
VITE_API_URL=http://localhost:8000
```

## Development

### Backend Development

```bash
cd backend
python -m backend.api.main
```

### Frontend Development

```bash
cd frontend
npm run dev
```

## License

MIT
