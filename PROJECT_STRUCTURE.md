# Ayvlo Project Structure

## Complete Organization

```
Beta/
├── backend/                    # Backend Services & API
│   ├── api/                    # FastAPI REST API
│   │   ├── main.py            # Main FastAPI application
│   │   └── routes/             # API route handlers
│   │       ├── health.py       # Health check endpoints
│   │       ├── anomalies.py    # Anomaly detection API
│   │       ├── causal.py       # Causal inference API
│   │       ├── actions.py      # Autonomous actions API
│   │       ├── nl2sql.py       # NL2SQL API
│   │       └── feedback.py     # Learning & feedback API
│   │
│   ├── services/               # Backend Services
│   │   ├── anomaly_detection/  # Anomaly Detection Engine
│   │   │   ├── engine.py
│   │   │   ├── detectors/      # Prophet, Isolation Forest, LSTM, Statistical
│   │   │   ├── performance.py
│   │   │   └── integration.py
│   │   │
│   │   ├── causal_inference/  # Causal Inference System
│   │   │   ├── engine.py
│   │   │   ├── methods/       # DID, PSM, IV, Granger, PC Algorithm
│   │   │   ├── graph.py
│   │   │   ├── explanation.py
│   │   │   └── counterfactual.py
│   │   │
│   │   ├── autonomous_action/  # Autonomous Action Engine
│   │   │   ├── engine.py
│   │   │   ├── agents/         # Payment, Churn, Campaign, Alert
│   │   │   ├── integrations/   # Stripe, Email, SMS, Slack, PagerDuty
│   │   │   ├── policy.py
│   │   │   ├── audit.py
│   │   │   └── transaction.py
│   │   │
│   │   ├── nl2sql/            # Natural Language to SQL
│   │   │   ├── engine.py
│   │   │   ├── llm_integration.py
│   │   │   ├── schema_mapper.py
│   │   │   ├── query_validator.py
│   │   │   ├── query_optimizer.py
│   │   │   ├── result_explainer.py
│   │   │   └── cache.py
│   │   │
│   │   ├── learning/           # Learning & Feedback Loop
│   │   │   ├── system.py
│   │   │   ├── feedback_store.py
│   │   │   ├── model_registry.py
│   │   │   ├── experiment_tracker.py
│   │   │   ├── retrainer.py
│   │   │   └── rollout.py
│   │   │
│   │   ├── streaming/          # Real-time Data Ingestion
│   │   │   ├── kafka_producer.py
│   │   │   ├── kafka_consumer.py
│   │   │   ├── webhook_listener.py
│   │   │   ├── cdc_handler.py
│   │   │   ├── dead_letter_queue.py
│   │   │   └── schema_registry.py
│   │   │
│   │   └── batch/             # Batch Processing
│   │       ├── airflow_dags.py
│   │       ├── duckdb_utils.py
│   │       ├── storage_utils.py
│   │       └── dbt_models.py
│   │
│   ├── utils/                  # Shared Utilities
│   │   ├── retry.py           # Exponential backoff
│   │   ├── validation.py      # Great Expectations
│   │   ├── monitoring.py      # Prometheus metrics
│   │   ├── high_water_mark.py # Incremental loading
│   │   └── exactly_once.py    # Exactly-once processing
│   │
│   ├── config/                 # Configuration
│   │   └── settings.py         # Pydantic settings
│   │
│   └── start.sh               # Startup script
│
├── frontend/                   # React Frontend
│   ├── src/
│   │   ├── pages/             # Page components
│   │   │   ├── Dashboard.jsx  # Main dashboard
│   │   │   ├── Anomalies.jsx  # Anomaly detection UI
│   │   │   ├── CausalAnalysis.jsx  # Causal inference UI
│   │   │   ├── Actions.jsx   # Autonomous actions UI
│   │   │   ├── NL2SQL.jsx    # Natural language querying UI
│   │   │   └── Feedback.jsx  # Learning & feedback UI
│   │   ├── components/         # Reusable components
│   │   ├── App.jsx            # Main app component
│   │   └── main.jsx            # Entry point
│   ├── public/                 # Static assets
│   ├── package.json
│   ├── vite.config.js
│   └── tailwind.config.js
│
├── examples/                   # Example usage scripts
│   ├── streaming_example.py
│   ├── anomaly_detection_example.py
│   ├── causal_inference_example.py
│   ├── autonomous_action_example.py
│   ├── nl2sql_example.py
│   └── learning_example.py
│
├── docker-compose.yml          # Infrastructure services
├── requirements.txt            # Python dependencies
├── README.md                   # Main documentation
└── STRUCTURE.md                # This file
```

## Service Architecture

### Backend Services

All services are self-contained in `backend/services/`:

1. **anomaly_detection/** - Multi-model anomaly detection
2. **causal_inference/** - Causal inference and explanations
3. **autonomous_action/** - Autonomous action execution
4. **nl2sql/** - Natural language to SQL conversion
5. **learning/** - Feedback loop and model improvement
6. **streaming/** - Real-time data ingestion
7. **batch/** - Batch processing components

### API Layer

FastAPI REST API in `backend/api/`:

- `/health` - Health checks
- `/api/v1/anomalies/*` - Anomaly detection endpoints
- `/api/v1/causal/*` - Causal inference endpoints
- `/api/v1/actions/*` - Autonomous action endpoints
- `/api/v1/nl2sql/*` - NL2SQL endpoints
- `/api/v1/feedback/*` - Feedback and learning endpoints

### Frontend

React frontend in `frontend/`:

- Dashboard - Overview
- Anomalies - Detection interface
- Causal Analysis - Explanation interface
- Actions - Action management
- NL2SQL - Query interface
- Feedback - Learning interface

## Running the System

### 1. Infrastructure
```bash
docker-compose up -d
```

### 2. Backend
```bash
cd backend
./start.sh
# OR
uvicorn backend.api.main:app --reload --port 8000
```

### 3. Frontend
```bash
cd frontend
npm install
npm run dev
```

## Import Paths

All imports use `backend.` prefix:

```python
from backend.services.anomaly_detection.engine import AnomalyDetectionEngine
from backend.services.causal_inference.engine import CausalInferenceEngine
from backend.services.autonomous_action.engine import AutonomousActionEngine
from backend.services.nl2sql.engine import NL2SQLEngine
from backend.services.learning.system import LearningSystem
from backend.utils.retry import exponential_backoff_retry
from backend.config.settings import settings
```

## API Documentation

Once backend is running:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

