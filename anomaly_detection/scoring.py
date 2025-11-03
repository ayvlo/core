"""Confidence scoring and severity classification."""
from typing import Dict, Optional
import logging
import numpy as np

logger = logging.getLogger(__name__)


class ConfidenceScorer:
    """Calculate confidence scores (0-100) for anomalies."""
    
    def __init__(self):
        """Initialize confidence scorer."""
        pass
    
    def calculate_confidence(
        self,
        votes: Dict[str, bool],
        model_confidences: Dict[str, float],
        model_weights: Dict[str, float]
    ) -> float:
        """
        Calculate overall confidence score (0-100) based on ensemble voting.
        
        Args:
            votes: Dictionary of model_name -> bool prediction
            model_confidences: Dictionary of model_name -> confidence (0-1)
            model_weights: Dictionary of model_name -> weight
            
        Returns:
            Confidence score from 0 to 100
        """
        # Count votes
        anomaly_votes = sum(1 for v in votes.values() if v)
        total_votes = len(votes)
        
        if total_votes == 0:
            return 0.0
        
        # Calculate agreement percentage
        agreement = anomaly_votes / total_votes
        
        # Weighted average of model confidences
        weighted_confidence = 0.0
        total_weight = 0.0
        
        for model_name in votes.keys():
            weight = model_weights.get(model_name, 0.25)
            confidence = model_confidences.get(model_name, 0.5)
            
            # Only include confidence from models that voted for anomaly
            if votes[model_name]:
                weighted_confidence += weight * confidence
                total_weight += weight
        
        # Normalize weighted confidence
        avg_model_confidence = weighted_confidence / total_weight if total_weight > 0 else 0.5
        
        # Combine agreement and model confidence
        # High agreement + high model confidence = high overall confidence
        overall_confidence = (agreement * 0.6 + avg_model_confidence * 0.4) * 100.0
        
        return min(100.0, max(0.0, overall_confidence))


class SeverityClassifier:
    """Classify anomaly severity (critical/high/medium/low)."""
    
    def __init__(
        self,
        critical_threshold: float = 85.0,
        high_threshold: float = 70.0,
        medium_threshold: float = 50.0
    ):
        """
        Initialize severity classifier.
        
        Args:
            critical_threshold: Confidence threshold for critical (default 85)
            high_threshold: Confidence threshold for high (default 70)
            medium_threshold: Confidence threshold for medium (default 50)
        """
        self.critical_threshold = critical_threshold
        self.high_threshold = high_threshold
        self.medium_threshold = medium_threshold
    
    def classify(
        self,
        confidence: float,
        deviation: Optional[float] = None
    ) -> str:
        """
        Classify anomaly severity.
        
        Args:
            confidence: Confidence score (0-100)
            deviation: Optional deviation from expected value
            
        Returns:
            Severity level: 'critical', 'high', 'medium', or 'low'
        """
        # Adjust thresholds based on deviation if provided
        if deviation is not None:
            # Large deviations increase severity
            abs_deviation = abs(deviation)
            if abs_deviation > 3.0:  # > 3 standard deviations
                # Boost severity by one level
                effective_confidence = min(100.0, confidence + 10.0)
            elif abs_deviation > 2.0:  # > 2 standard deviations
                effective_confidence = min(100.0, confidence + 5.0)
            else:
                effective_confidence = confidence
        else:
            effective_confidence = confidence
        
        # Classify based on thresholds
        if effective_confidence >= self.critical_threshold:
            return "critical"
        elif effective_confidence >= self.high_threshold:
            return "high"
        elif effective_confidence >= self.medium_threshold:
            return "medium"
        else:
            return "low"
    
    def get_severity_score(self, severity: str) -> int:
        """
        Get numerical score for severity (for sorting/filtering).
        
        Args:
            severity: Severity level string
            
        Returns:
            Numerical score (higher = more severe)
        """
        severity_scores = {
            "critical": 4,
            "high": 3,
            "medium": 2,
            "low": 1
        }
        return severity_scores.get(severity.lower(), 0)

