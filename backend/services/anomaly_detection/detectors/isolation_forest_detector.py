"""Isolation Forest detector for multivariate outlier detection."""
from typing import List, Optional
import logging
import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from backend.services.anomaly_detection.detectors.base_detector import BaseDetector

logger = logging.getLogger(__name__)


class IsolationForestDetector(BaseDetector):
    """
    Isolation Forest detector for unusual combinations.
    
    Ideal for detecting:
    - High churn + low signups
    - Unusual metric combinations
    - Multivariate outliers
    - Point anomalies in feature space
    """
    
    def __init__(
        self,
        contamination: float = 0.1,
        n_estimators: int = 100,
        max_samples: float = 0.8,
        random_state: int = 42,
        n_jobs: int = -1
    ):
        """
        Initialize Isolation Forest detector.
        
        Args:
            contamination: Expected proportion of anomalies (0.0 to 0.5)
            n_estimators: Number of trees in the forest
            max_samples: Proportion of samples to use for each tree
            random_state: Random seed for reproducibility
            n_jobs: Number of parallel jobs (-1 for all cores)
        """
        self.model: Optional[IsolationForest] = None
        self.scaler: Optional[StandardScaler] = None
        self.contamination = contamination
        self.n_estimators = n_estimators
        self.max_samples = max_samples
        self.random_state = random_state
        self.n_jobs = n_jobs
        self.is_fitted = False
        self.feature_names: Optional[List[str]] = None
    
    def _prepare_features(self, data: pd.DataFrame, metric_name: str = "value") -> pd.DataFrame:
        """
        Prepare features for Isolation Forest.
        
        Extracts:
        - Current metric value
        - Rolling statistics (mean, std)
        - Lagged values
        - Time-based features (if timestamp available)
        """
        features = pd.DataFrame(index=data.index)
        
        # Primary metric
        features['value'] = data[metric_name]
        
        # Rolling statistics
        for window in [3, 7, 14, 30]:
            if len(data) > window:
                features[f'rolling_mean_{window}'] = data[metric_name].rolling(window=window, min_periods=1).mean()
                features[f'rolling_std_{window}'] = data[metric_name].rolling(window=window, min_periods=1).std().fillna(0)
        
        # Lagged values
        for lag in [1, 2, 3]:
            features[f'lag_{lag}'] = data[metric_name].shift(lag).bfill()
        
        # Time-based features (if timestamp available)
        if 'timestamp' in data.columns:
            timestamp = pd.to_datetime(data['timestamp'])
            features['hour'] = timestamp.dt.hour
            features['day_of_week'] = timestamp.dt.dayofweek
            features['day_of_month'] = timestamp.dt.day
            features['month'] = timestamp.dt.month
        
        # Fill NaN values
        features = features.bfill().fillna(0)
        
        return features
    
    def fit(self, data: pd.DataFrame, metric_name: str = "value"):
        """Fit Isolation Forest model on historical data."""
        try:
            # Prepare features
            features = self._prepare_features(data, metric_name)
            
            if len(features) < 10:
                logger.warning("Insufficient data for Isolation Forest (need at least 10 points)")
                return
            
            # Standardize features
            self.scaler = StandardScaler()
            features_scaled = self.scaler.fit_transform(features)
            
            # Fit Isolation Forest
            self.model = IsolationForest(
                contamination=self.contamination,
                n_estimators=self.n_estimators,
                max_samples=self.max_samples,
                random_state=self.random_state,
                n_jobs=self.n_jobs
            )
            
            self.model.fit(features_scaled)
            self.feature_names = features.columns.tolist()
            self.is_fitted = True
            
            logger.info(f"Isolation Forest fitted on {len(features)} data points with {len(features.columns)} features")
            
        except Exception as e:
            logger.error(f"Error fitting Isolation Forest: {e}")
            self.is_fitted = False
    
    def predict(self, data: pd.DataFrame, metric_name: str = "value") -> List[bool]:
        """
        Predict anomalies using Isolation Forest.
        
        Returns True for anomalies (outliers), False for normal points.
        """
        if not self.is_fitted or self.model is None or self.scaler is None:
            # Auto-fit if not already fitted
            self.fit(data, metric_name)
            if not self.is_fitted:
                return [False] * len(data)
        
        try:
            # Prepare features
            features = self._prepare_features(data, metric_name)
            
            # Ensure feature consistency
            if self.feature_names:
                # Add missing features with zeros
                for col in self.feature_names:
                    if col not in features.columns:
                        features[col] = 0
                # Select only the features used during training
                features = features[self.feature_names]
            
            # Standardize
            features_scaled = self.scaler.transform(features)
            
            # Predict (returns -1 for anomalies, 1 for normal)
            predictions = self.model.predict(features_scaled)
            
            # Convert to boolean (True = anomaly)
            anomalies = [pred == -1 for pred in predictions]
            
            return anomalies
            
        except Exception as e:
            logger.error(f"Error in Isolation Forest prediction: {e}")
            return [False] * len(data)
    
    def get_confidence_scores(self, data: pd.DataFrame, metric_name: str = "value") -> List[float]:
        """
        Get confidence scores based on anomaly scores from Isolation Forest.
        
        Lower scores = more anomalous = higher confidence
        """
        if not self.is_fitted or self.model is None or self.scaler is None:
            return [0.0] * len(data)
        
        try:
            # Prepare features
            features = self._prepare_features(data, metric_name)
            
            # Ensure feature consistency
            if self.feature_names:
                for col in self.feature_names:
                    if col not in features.columns:
                        features[col] = 0
                features = features[self.feature_names]
            
            # Standardize
            features_scaled = self.scaler.transform(features)
            
            # Get anomaly scores (negative scores = more anomalous)
            scores = self.model.score_samples(features_scaled)
            
            # Normalize to 0-1 range (lower scores = higher confidence in anomaly)
            # Isolation Forest scores are typically in [-0.5, 0.5]
            min_score = scores.min()
            max_score = scores.max()
            score_range = max_score - min_score if max_score != min_score else 1.0
            
            # Convert to confidence: lower score = higher confidence in anomaly
            confidences = []
            for score in scores:
                # Normalize score to [0, 1] and invert (lower score = higher confidence)
                normalized = (score - min_score) / score_range
                confidence = 1.0 - normalized  # Invert: lower scores = higher confidence
                confidences.append(max(0.0, min(1.0, confidence)))
            
            return confidences
            
        except Exception as e:
            logger.error(f"Error calculating Isolation Forest confidence: {e}")
            return [0.0] * len(data)

