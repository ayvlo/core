# Ayvlo Project Structure

## Overview

Organized into backend and frontend architecture:

```
Beta/
├── backend/                 # Backend services and API
│   ├── api/                 # FastAPI REST API
│   │   ├── main.py         # Main FastAPI application
│   │   └── routes/         # API route handlers
│   │       ├── health.py
│   │       ├── anomalies.py
│   │       ├── causal.py
│   │       ├── actions.py
│   │       ├── nl2sql.py
│   │       └── feedback.py
│   ├── services/           # Backend services
│   │   ├── anomaly_detection/
│   │   ├── causal_inference/
│   │   ├── autonomous_action/
│   │   ├── nl2sql/
│   │   ├── learning/
│   │   ├── streaming/
│   │   └── batch/
│   ├── utils/              # Shared utilities
│   │   ├── retry.py
│   │   ├── validation.py
│   │   ├── monitoring.py
│   │   ├── exactly_once.py
│   │   └── high_water_mark.py
│   └── config/             # Configuration
│       └── settings.py
│
├── frontend/               # React frontend
│   ├── src/
│   │   ├── pages/          # Page components
│   │   │   ├── Dashboard.jsx
│   │   │   ├── Anomalies.jsx
│   │   │   ├── CausalAnalysis.jsx
│   │   │   ├── Actions.jsx
│   │   │   ├── NL2SQL.jsx
│   │   │   └── Feedback.jsx
│   │   ├── components/     # Reusable components
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── public/
│   ├── package.json
│   └── vite.config.js
│
├── docker-compose.yml      # Infrastructure services
├── requirements.txt        # Python dependencies
├── .env.example           # Environment variables template
└── README.md              # Main documentation
```

## Backend Services

All services are under `backend/services/`:

1. **anomaly_detection/** - Multi-model anomaly detection
2. **causal_inference/** - Causal inference and explanations
3. **autonomous_action/** - Autonomous action execution
4. **nl2sql/** - Natural language to SQL
5. **learning/** - Feedback loop and model improvement
6. **streaming/** - Real-time data ingestion
7. **batch/** - Batch processing components

## API Endpoints

FastAPI REST API under `backend/api/`:

- `GET /health` - Health check
- `POST /api/v1/anomalies/detect` - Detect anomalies
- `POST /api/v1/causal/explain` - Explain anomaly
- `POST /api/v1/actions/execute` - Execute action
- `POST /api/v1/nl2sql/query` - NL2SQL query
- `POST /api/v1/feedback/submit` - Submit feedback

## Frontend Pages

React frontend under `frontend/src/pages/`:

- Dashboard - Overview and stats
- Anomalies - Anomaly detection interface
- Causal Analysis - Causal inference explanations
- Actions - Autonomous action management
- NL2SQL - Natural language querying
- Feedback - Learning and feedback interface

## Running the System

### Backend
```bash
cd backend
uvicorn backend.api.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Infrastructure
```bash
docker-compose up -d
```

