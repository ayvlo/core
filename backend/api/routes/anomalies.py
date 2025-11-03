"""Anomaly detection API endpoints."""
from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
import pandas as pd
import logging

from backend.services.anomaly_detection.engine import AnomalyDetectionEngine, AnomalyResult
from backend.services.anomaly_detection.performance import PerformanceOptimizedEngine
from backend.utils.exceptions import (
    AnomalyDetectionError,
    ValidationError
)

logger = logging.getLogger(__name__)
router = APIRouter()


class AnomalyDetectionRequest(BaseModel):
    """Request for anomaly detection."""
    metric_stream: List[Dict[str, Any]] = Field(..., min_items=1, description="Time series data for analysis")
    metric_name: str = Field("value", description="Name of the metric column")
    timestamp_column: str = Field("timestamp", description="Name of the timestamp column")


class AnomalyResponse(BaseModel):
    """Response from anomaly detection."""
    anomalies: List[Dict[str, Any]] = Field(..., description="Detected anomalies")
    total_analyzed: int = Field(..., description="Total number of data points analyzed")
    anomalies_count: int = Field(..., description="Number of anomalies detected")
    execution_time: float = Field(..., description="Detection execution time in seconds")
    confidence: float = Field(..., ge=0.0, le=100.0, description="Average confidence score (0-100)")


@router.post("/detect", response_model=AnomalyResponse)
async def detect_anomalies(request: AnomalyDetectionRequest) -> AnomalyResponse:
    """
    Detect anomalies in metric stream using ensemble models.
    
    This endpoint analyzes time series data using multiple detection models
    (Prophet, Isolation Forest, LSTM Autoencoder, Statistical) and returns
    anomalies with confidence scores and severity classifications.
    
    Args:
        request: Anomaly detection request with metric stream data
        
    Returns:
        AnomalyResponse containing detected anomalies and analysis metadata
        
    Raises:
        ValidationError: If input data is invalid or missing required fields
        AnomalyDetectionError: If anomaly detection fails
    """
    try:
        # Validate request
        if not request.metric_stream:
            raise ValidationError(
                message="Metric stream cannot be empty",
                error_code="EMPTY_METRIC_STREAM",
                details={}
            )
        
        # Convert to DataFrame
        try:
            df = pd.DataFrame(request.metric_stream)
        except Exception as e:
            raise ValidationError(
                message=f"Invalid metric stream format: {str(e)}",
                error_code="INVALID_METRIC_STREAM_FORMAT",
                details={"original_error": str(e)}
            )
        
        # Validate required columns
        if request.metric_name not in df.columns:
            raise ValidationError(
                message=f"Metric column '{request.metric_name}' not found in data",
                error_code="MISSING_METRIC_COLUMN",
                details={"available_columns": list(df.columns), "requested_column": request.metric_name}
            )
        
        if request.timestamp_column not in df.columns:
            raise ValidationError(
                message=f"Timestamp column '{request.timestamp_column}' not found in data",
                error_code="MISSING_TIMESTAMP_COLUMN",
                details={"available_columns": list(df.columns), "requested_column": request.timestamp_column}
            )
        
        # Initialize engine
        engine = PerformanceOptimizedEngine()
        
        # Detect anomalies
        results = engine.detect(
            metric_stream=df,
            metric_name=request.metric_name,
            timestamp_column=request.timestamp_column
        )
        
        # Filter anomalies
        anomalies = [
            {
                "is_anomaly": r.is_anomaly,
                "confidence": r.confidence,
                "severity": r.severity,
                "metric_value": r.metric_value,
                "timestamp": r.timestamp.isoformat() if hasattr(r.timestamp, 'isoformat') else str(r.timestamp),
                "model_votes": r.model_votes
            }
            for r in results if r.is_anomaly
        ]
        
        # Calculate average confidence
        if anomalies:
            avg_confidence = sum(r.confidence for r in results if r.is_anomaly) / len(anomalies)
        else:
            avg_confidence = 0.0
        
        # Extract execution time
        execution_time = results[0].execution_time if results and hasattr(results[0], 'execution_time') else 0.0
        
        logger.info(
            f"Anomaly detection completed",
            extra={
                "total_analyzed": len(results),
                "anomalies_detected": len(anomalies),
                "execution_time": execution_time
            }
        )
        
        return AnomalyResponse(
            anomalies=anomalies,
            total_analyzed=len(results),
            anomalies_count=len(anomalies),
            execution_time=execution_time,
            confidence=avg_confidence
        )
    
    except ValidationError:
        raise
    except AnomalyDetectionError:
        raise
    except Exception as e:
        logger.exception(f"Unexpected error in anomaly detection: {e}")
        raise AnomalyDetectionError(
            message="An unexpected error occurred during anomaly detection",
            error_code="UNEXPECTED_DETECTION_ERROR",
            details={"original_error": str(e)}
        )


@router.get("/model-metrics")
async def get_model_metrics() -> Dict[str, Any]:
    """
    Get anomaly detection model performance metrics.
    
    Returns metrics about the ensemble models including accuracy,
    precision, recall, and model weights.
    
    Returns:
        Dictionary containing model performance metrics
        
    Raises:
        AnomalyDetectionError: If metrics retrieval fails
    """
    try:
        engine = AnomalyDetectionEngine()
        metrics = engine.get_model_metrics()
        
        logger.debug("Retrieved anomaly detection model metrics")
        
        return metrics
    
    except Exception as e:
        logger.exception(f"Error retrieving model metrics: {e}")
        raise AnomalyDetectionError(
            message="Failed to retrieve model metrics",
            error_code="METRICS_RETRIEVAL_ERROR",
            details={"original_error": str(e)}
        )

