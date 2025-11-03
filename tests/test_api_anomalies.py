"""Tests for anomaly detection API endpoints."""
import pytest
from fastapi.testclient import TestClient
from backend.api.main import app
from tests.conftest import sample_metric_stream, empty_metric_stream


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


def test_detect_anomalies_success(client, sample_metric_stream):
    """Test successful anomaly detection."""
    # Convert DataFrame to dict format for API
    metric_data = sample_metric_stream.to_dict('records')
    
    response = client.post(
        "/api/v1/anomalies/detect",
        json={
            "metric_stream": metric_data[:100],  # Use subset for faster testing
            "metric_name": "value",
            "timestamp_column": "timestamp"
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert "anomalies" in data
    assert "total_analyzed" in data
    assert "anomalies_count" in data
    assert "execution_time" in data
    assert "confidence" in data
    
    assert isinstance(data["anomalies"], list)
    assert data["total_analyzed"] > 0
    assert data["anomalies_count"] >= 0
    assert 0 <= data["confidence"] <= 100


def test_detect_anomalies_empty_stream(client):
    """Test anomaly detection with empty metric stream."""
    response = client.post(
        "/api/v1/anomalies/detect",
        json={
            "metric_stream": [],
            "metric_name": "value",
            "timestamp_column": "timestamp"
        }
    )
    
    # Should return 422 (validation error) or 400
    assert response.status_code in [400, 422]


def test_detect_anomalies_missing_column(client):
    """Test anomaly detection with missing metric column."""
    response = client.post(
        "/api/v1/anomalies/detect",
        json={
            "metric_stream": [
                {"timestamp": "2024-01-01T00:00:00", "value": 100}
            ],
            "metric_name": "nonexistent_column",
            "timestamp_column": "timestamp"
        }
    )
    
    # Should return validation error
    assert response.status_code in [400, 422]
    data = response.json()
    assert "error" in data or "detail" in data


def test_get_model_metrics(client):
    """Test getting model metrics."""
    response = client.get("/api/v1/anomalies/model-metrics")
    
    assert response.status_code == 200
    data = response.json()
    
    # Should return metrics dictionary
    assert isinstance(data, dict)

