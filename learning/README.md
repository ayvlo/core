# Learning & Feedback Loop

**System that gets smarter over time.**

This system continuously improves through feedback collection, model retraining, A/B testing, and gradual rollout.

## Overview

The Learning System enables:

- ✅ **Feedback Collection** - Collect user feedback on predictions
- ✅ **Model Retraining** - Retrain models with feedback data
- ✅ **A/B Testing** - Test new models against current models
- ✅ **Gradual Rollout** - Gradually deploy improved models
- ✅ **MLflow Integration** - Model versioning and tracking
- ✅ **Experiment Tracking** - Track A/B test results

## Architecture

```
Feedback Collection
    ↓
Feedback Store
    ↓
Retraining Trigger (if threshold reached)
    ↓
Model Retraining
    ↓
Model Registry (MLflow)
    ↓
A/B Testing
    ↓
Gradual Rollout (if significant)
    ↓
Full Deployment
```

## Quick Start

### Basic Usage

```python
from learning.system import LearningSystem, Feedback, FeedbackType

# Initialize learning system
system = LearningSystem(feedback_threshold=100)

# Collect feedback
feedback = Feedback(
    feedback_type=FeedbackType.ANOMALY_CORRECTION,
    model_id="anomaly_detector",
    prediction_id="pred_123",
    user_id="user_1",
    is_correct=False,
    correct_answer=True,
    comments="This was actually an anomaly"
)

# Incorporate feedback
system.incorporate_feedback(feedback)

# System automatically retrains when threshold reached
```

### Model Retraining

```python
# System automatically retrains when enough feedback accumulated
if system.should_retrain("anomaly_detector"):
    # Retraining triggered automatically
    # New model version registered in MLflow
    # A/B test experiment created
    pass
```

### A/B Testing

```python
# Create experiment
experiment = system.experiment_tracker.create_experiment(
    experiment_name="anomaly_detector_v2_test",
    control_model=current_model,
    treatment_model=new_model,
    metric="accuracy"
)

# Record results
system.experiment_tracker.record_result(
    experiment.experiment_id,
    group="control",
    value=0.85
)

system.experiment_tracker.record_result(
    experiment.experiment_id,
    group="treatment",
    value=0.88
)

# Check if significant
if system.experiment_tracker.is_significant(experiment.experiment_id):
    # Roll out new model
    system.gradual_rollout("v2.0", "anomaly_detector")
```

### Gradual Rollout

```python
# Start gradual rollout
rollout = system.gradual_rollout(
    new_model_version="v2.0",
    model_id="anomaly_detector",
    initial_percentage=0.1  # Start at 10%
)

# System automatically increments:
# 10% -> 20% -> 30% -> ... -> 100%
# (configurable increment and interval)
```

## Components

### 1. LearningSystem

Main orchestrator for the learning loop.

```python
system = LearningSystem(
    feedback_threshold=100,  # Retrain after 100 feedback entries
    enable_mlflow=True,
    mlflow_tracking_uri="http://localhost:5000"
)
```

### 2. FeedbackStore

Stores and manages feedback.

```python
from learning.feedback_store import FeedbackStore

store = FeedbackStore()

# Add feedback
store.add(feedback)

# Get feedback
feedback = store.get_feedback(
    model_id="anomaly_detector",
    days=30
)

# Count feedback
count = store.count_feedback("anomaly_detector")
```

### 3. ModelRegistry

MLflow integration for model versioning.

```python
from learning.model_registry import ModelRegistry

registry = ModelRegistry(enable_mlflow=True)

# Register model
version = registry.register_model(
    model_name="anomaly_detector",
    model=model,
    metrics={"accuracy": 0.95},
    tags={"type": "ensemble"}
)

# Get model
model = registry.get_model(
    model_name="anomaly_detector",
    version="2"
)
```

### 4. ExperimentTracker

A/B testing and experiment management.

```python
from learning.experiment_tracker import ExperimentTracker

tracker = ExperimentTracker(model_registry=registry)

# Create experiment
experiment = tracker.create_experiment(
    experiment_name="test_v2",
    control_model=model_v1,
    treatment_model=model_v2,
    metric="accuracy"
)

# Get results
results = tracker.get_results(experiment.experiment_id)
```

### 5. ModelRetrainer

Retrains models with feedback.

```python
from learning.retrainer import ModelRetrainer

retrainer = ModelRetrainer(model_registry=registry)

# Retrain model
new_model = retrainer.retrain(
    model_id="anomaly_detector",
    current_model=current_model,
    feedback=feedback_list
)
```

### 6. GradualRollout

Gradually deploys new models.

```python
from learning.rollout import GradualRollout

rollout = GradualRollout(model_registry=registry)

# Start rollout
config = rollout.start_rollout(
    model_name="anomaly_detector",
    new_version="v2.0",
    initial_percentage=0.1,
    increment_percentage=0.1,
    increment_interval_hours=24
)

# Get current percentage
percentage = rollout.get_rollout_percentage("anomaly_detector")
```

## Feedback Types

- **ANOMALY_CORRECTION** - Feedback on anomaly detection
- **CAUSAL_EXPLANATION** - Feedback on causal explanations
- **ACTION_RESULT** - Feedback on autonomous actions
- **NL2SQL_CORRECTION** - Feedback on NL2SQL queries
- **USER_RATING** - User ratings (1-5 scale)

## Workflow

1. **Feedback Collection** - Users provide feedback on predictions
2. **Feedback Storage** - Feedback stored with metadata
3. **Retraining Trigger** - System checks if threshold reached
4. **Model Retraining** - Retrain model with feedback data
5. **Model Registration** - Register new model version in MLflow
6. **A/B Testing** - Create experiment comparing new vs. current model
7. **Statistical Analysis** - Check if new model is significantly better
8. **Gradual Rollout** - Gradually deploy new model (10% -> 20% -> ... -> 100%)
9. **Monitoring** - Monitor performance and collect more feedback

## Integration

### With Anomaly Detection

```python
from anomaly_detection.engine import AnomalyDetectionEngine
from learning.system import LearningSystem, Feedback, FeedbackType

# Initialize systems
detector = AnomalyDetectionEngine()
learning = LearningSystem()

# Detect anomaly
results = detector.detect(metric_stream)

# Collect feedback
for result in results:
    if result.is_anomaly:
        # User provides feedback
        feedback = Feedback(
            feedback_type=FeedbackType.ANOMALY_CORRECTION,
            model_id="anomaly_detector",
            prediction_id=result.id,
            is_correct=True,  # User confirms it's an anomaly
            metadata={'confidence': result.confidence}
        )
        learning.incorporate_feedback(feedback)
```

### With Causal Inference

```python
# After causal explanation
explanation = causal_engine.explain_anomaly(anomaly, context_data)

# User provides feedback
feedback = Feedback(
    feedback_type=FeedbackType.CAUSAL_EXPLANATION,
    model_id="causal_inference",
    is_correct=True,
    user_rating=5,  # Excellent explanation
    comments="Great explanation, very helpful"
)
learning.incorporate_feedback(feedback)
```

## Performance Tracking

```python
# Get model performance
performance = system.get_model_performance(
    model_id="anomaly_detector",
    days=30
)

print(f"Accuracy: {performance['accuracy']:.2%}")
print(f"Average rating: {performance['average_rating']:.2f}")
print(f"Total feedback: {performance['total_feedback']}")
```

## Best Practices

1. **Feedback Threshold** - Set threshold based on model complexity
2. **A/B Testing** - Run A/B tests for at least 1 week
3. **Gradual Rollout** - Use 10% increments with 24-hour intervals
4. **Monitoring** - Monitor performance metrics during rollout
5. **Rollback** - Have rollback plan if new model underperforms

## Configuration

```python
system = LearningSystem(
    feedback_threshold=100,  # Retrain after 100 feedback entries
    enable_mlflow=True,
    mlflow_tracking_uri="http://localhost:5000"
)
```

## MLflow Setup

1. **Start MLflow Server**:
```bash
mlflow server --host 0.0.0.0 --port 5000
```

2. **Set Tracking URI**:
```python
system = LearningSystem(
    mlflow_tracking_uri="http://localhost:5000"
)
```

## License

MIT

