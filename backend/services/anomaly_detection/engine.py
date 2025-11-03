"""Multi-model ensemble anomaly detection engine."""
from typing import Dict, List, Any, Optional, Tuple
import logging
import time
import numpy as np
import pandas as pd
from collections import defaultdict
from dataclasses import dataclass

from backend.services.anomaly_detection.detectors.prophet_detector import ProphetDetector
from backend.services.anomaly_detection.detectors.isolation_forest_detector import IsolationForestDetector
from backend.services.anomaly_detection.detectors.lstm_autoencoder import LSTMAutoencoder
from backend.services.anomaly_detection.detectors.statistical_detector import StatisticalDetector
from backend.services.anomaly_detection.scoring import ConfidenceScorer, SeverityClassifier

logger = logging.getLogger(__name__)


@dataclass
class AnomalyResult:
    """Result from anomaly detection."""
    is_anomaly: bool
    confidence: float  # 0-100
    severity: str  # critical/high/medium/low
    model_votes: Dict[str, bool]  # Individual model predictions
    model_confidences: Dict[str, float]  # Individual model confidences
    timestamp: float
    metric_value: float
    expected_value: Optional[float] = None
    deviation: Optional[float] = None


class AnomalyDetectionEngine:
    """
    Multi-model ensemble anomaly detection engine.
    
    The brain of Ayvlo - autonomous anomaly detection using:
    - Prophet for seasonal patterns (daily, weekly, monthly MRR cycles)
    - Isolation Forest for unusual combinations (high churn + low signups)
    - LSTM Autoencoder for complex temporal dependencies
    - Statistical methods for simple threshold violations
    """
    
    def __init__(
        self,
        model_weights: Optional[Dict[str, float]] = None,
        enable_performance_mode: bool = True
    ):
        """
        Initialize the anomaly detection engine.
        
        Args:
            model_weights: Initial weights for models (defaults to equal weights)
            enable_performance_mode: Enable optimizations for large-scale processing
        """
        # Initialize models
        self.models = {
            'prophet': ProphetDetector(),
            'isolation_forest': IsolationForestDetector(),
            'lstm_autoencoder': LSTMAutoencoder(enable_performance_mode=enable_performance_mode),
            'statistical': StatisticalDetector()
        }
        
        # Model weights (initialized to equal weights, updated based on accuracy)
        self.model_weights = model_weights or {
            'prophet': 0.25,
            'isolation_forest': 0.25,
            'lstm_autoencoder': 0.25,
            'statistical': 0.25
        }
        
        # Historical accuracy tracking for weighted voting
        self.model_accuracy = defaultdict(lambda: {'true_positives': 0, 'false_positives': 0, 'total': 0})
        
        # Confidence scorer and severity classifier
        self.confidence_scorer = ConfidenceScorer()
        self.severity_classifier = SeverityClassifier()
        
        # Performance mode
        self.enable_performance_mode = enable_performance_mode
        
        logger.info("Initialized AnomalyDetectionEngine with ensemble of 4 models")
    
    def detect(
        self,
        metric_stream: pd.DataFrame,
        metric_name: str = "value",
        timestamp_column: str = "timestamp"
    ) -> List[AnomalyResult]:
        """
        Detect anomalies in a metric stream using ensemble voting.
        
        Args:
            metric_stream: DataFrame with timestamp and metric values
            metric_name: Name of the metric column
            timestamp_column: Name of the timestamp column
            
        Returns:
            List of AnomalyResult objects
        """
        start_time = time.time()
        
        if metric_stream.empty:
            logger.warning("Empty metric stream provided")
            return []
        
        # Ensure proper data types
        metric_stream = metric_stream.copy()
        if timestamp_column in metric_stream.columns:
            metric_stream[timestamp_column] = pd.to_datetime(metric_stream[timestamp_column])
        
        # Get predictions from all models
        model_predictions = {}
        model_confidences = {}
        
        for model_name, model in self.models.items():
            try:
                predictions = model.predict(metric_stream, metric_name=metric_name)
                model_predictions[model_name] = predictions
                
                # Get model-specific confidences
                confidences = model.get_confidence_scores(metric_stream, metric_name=metric_name)
                model_confidences[model_name] = confidences
                
            except Exception as e:
                logger.error(f"Error in {model_name} prediction: {e}")
                # Fallback: mark all as normal if model fails
                model_predictions[model_name] = [False] * len(metric_stream)
                model_confidences[model_name] = [0.0] * len(metric_stream)
        
        # Ensemble voting with weighted consensus
        results = []
        for idx in range(len(metric_stream)):
            # Get votes from each model
            votes = {name: predictions[idx] for name, predictions in model_predictions.items()}
            
            # Calculate weighted consensus
            is_anomaly, ensemble_confidence = self._weighted_consensus(
                votes,
                {name: confidences[idx] for name, confidences in model_confidences.items()}
            )
            
            # Calculate overall confidence
            confidence = self.confidence_scorer.calculate_confidence(
                votes=votes,
                model_confidences={name: confidences[idx] for name, confidences in model_confidences.items()},
                model_weights=self.model_weights
            )
            
            # Classify severity
            severity = self.severity_classifier.classify(
                confidence=confidence,
                deviation=self._calculate_deviation(metric_stream.iloc[idx], metric_name) if is_anomaly else None
            )
            
            # Get timestamp properly
            timestamp_val = metric_stream.iloc[idx].get(timestamp_column)
            if timestamp_val is None:
                timestamp_val = time.time()
            elif hasattr(timestamp_val, 'timestamp'):
                timestamp_val = timestamp_val.timestamp()
            elif isinstance(timestamp_val, pd.Timestamp):
                timestamp_val = timestamp_val.timestamp()
            
            # Create result
            result = AnomalyResult(
                is_anomaly=is_anomaly,
                confidence=confidence,
                severity=severity,
                model_votes=votes,
                model_confidences={name: confidences[idx] for name, confidences in model_confidences.items()},
                timestamp=timestamp_val,
                metric_value=float(metric_stream.iloc[idx][metric_name])
            )
            
            results.append(result)
        
        processing_time = time.time() - start_time
        logger.info(
            f"Processed {len(metric_stream)} data points in {processing_time:.3f}s "
            f"({len(metric_stream)/processing_time:.0f} points/sec)"
        )
        
        return results
    
    def _weighted_consensus(
        self,
        votes: Dict[str, bool],
        model_confidences: Dict[str, float]
    ) -> Tuple[bool, float]:
        """
        Calculate weighted consensus from model votes.
        
        Args:
            votes: Dictionary of model_name -> bool prediction
            model_confidences: Dictionary of model_name -> confidence score
            
        Returns:
            Tuple of (is_anomaly, ensemble_confidence)
        """
        # Calculate weighted anomaly score
        anomaly_score = 0.0
        total_weight = 0.0
        
        for model_name, is_anomaly_vote in votes.items():
            weight = self.model_weights.get(model_name, 0.25)
            confidence = model_confidences.get(model_name, 0.5)
            
            # Weighted contribution: vote * weight * confidence
            if is_anomaly_vote:
                anomaly_score += weight * confidence
            else:
                anomaly_score -= weight * (1 - confidence)
            
            total_weight += weight
        
        # Normalize
        normalized_score = anomaly_score / total_weight if total_weight > 0 else 0.0
        
        # Threshold for anomaly detection (can be tuned)
        is_anomaly = normalized_score > 0.5
        
        # Ensemble confidence based on agreement
        agreement = sum(1 for v in votes.values() if v == is_anomaly) / len(votes)
        ensemble_confidence = agreement * 100.0
        
        return is_anomaly, ensemble_confidence
    
    def _calculate_deviation(self, row: pd.Series, metric_name: str) -> Optional[float]:
        """Calculate deviation from expected value."""
        # This would be calculated based on model predictions
        # For now, return None (to be enhanced with expected value tracking)
        return None
    
    def update_model_accuracy(
        self,
        model_name: str,
        is_true_positive: bool,
        is_false_positive: bool
    ):
        """
        Update historical accuracy for a model.
        
        Args:
            model_name: Name of the model
            is_true_positive: Whether the prediction was a true positive
            is_false_positive: Whether the prediction was a false positive
        """
        if is_true_positive:
            self.model_accuracy[model_name]['true_positives'] += 1
        elif is_false_positive:
            self.model_accuracy[model_name]['false_positives'] += 1
        
        self.model_accuracy[model_name]['total'] += 1
        
        # Update model weights based on accuracy
        self._update_model_weights()
    
    def _update_model_weights(self):
        """Update model weights based on historical accuracy."""
        if not any(acc['total'] > 0 for acc in self.model_accuracy.values()):
            return
        
        # Calculate accuracy scores
        accuracy_scores = {}
        for model_name in self.models.keys():
            acc = self.model_accuracy[model_name]
            if acc['total'] > 0:
                # Accuracy = (TP) / (TP + FP)
                tp = acc['true_positives']
                fp = acc['false_positives']
                accuracy_scores[model_name] = tp / (tp + fp + 1e-6)  # Avoid division by zero
            else:
                accuracy_scores[model_name] = 0.5  # Default neutral
        
        # Normalize weights so they sum to 1.0
        total_score = sum(accuracy_scores.values())
        if total_score > 0:
            self.model_weights = {
                name: score / total_score
                for name, score in accuracy_scores.items()
            }
        
        logger.debug(f"Updated model weights: {self.model_weights}")
    
    def get_model_metrics(self) -> Dict[str, Dict[str, Any]]:
        """Get metrics for each model."""
        metrics = {}
        for model_name in self.models.keys():
            acc = self.model_accuracy[model_name]
            metrics[model_name] = {
                'true_positives': acc['true_positives'],
                'false_positives': acc['false_positives'],
                'total_predictions': acc['total'],
                'accuracy': acc['true_positives'] / (acc['true_positives'] + acc['false_positives'] + 1e-6),
                'weight': self.model_weights.get(model_name, 0.25)
            }
        return metrics

