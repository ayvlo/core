"""Statistical detector using Z-score and IQR methods."""
from typing import List, Optional
import logging
import pandas as pd
import numpy as np
from scipy import stats

from backend.services.anomaly_detection.detectors.base_detector import BaseDetector

logger = logging.getLogger(__name__)


class StatisticalDetector(BaseDetector):
    """
    Statistical detector for simple threshold violations.
    
    Uses:
    - Z-score method (mean ± N standard deviations)
    - IQR method (Interquartile Range)
    - Moving average deviations
    """
    
    def __init__(
        self,
        z_score_threshold: float = 3.0,
        iqr_multiplier: float = 1.5,
        use_rolling_stats: bool = True,
        rolling_window: int = 30
    ):
        """
        Initialize statistical detector.
        
        Args:
            z_score_threshold: Z-score threshold (default 3.0 = 3-sigma)
            iqr_multiplier: IQR multiplier for outlier detection (default 1.5)
            use_rolling_stats: Use rolling statistics instead of global
            rolling_window: Window size for rolling statistics
        """
        self.z_score_threshold = z_score_threshold
        self.iqr_multiplier = iqr_multiplier
        self.use_rolling_stats = use_rolling_stats
        self.rolling_window = rolling_window
        
        # Training statistics (if not using rolling stats)
        self.mean: Optional[float] = None
        self.std: Optional[float] = None
        self.q1: Optional[float] = None
        self.q3: Optional[float] = None
        self.is_fitted = False
    
    def fit(self, data: pd.DataFrame, metric_name: str = "value"):
        """Calculate statistics from historical data."""
        try:
            values = data[metric_name].values
            
            # Remove NaN and infinite values
            values = values[~np.isnan(values)]
            values = values[~np.isinf(values)]
            
            if len(values) < 5:
                logger.warning("Insufficient data for statistical detector")
                return
            
            self.mean = np.mean(values)
            self.std = np.std(values)
            
            # Calculate quartiles for IQR
            self.q1 = np.percentile(values, 25)
            self.q3 = np.percentile(values, 75)
            
            self.is_fitted = True
            
            logger.info(f"Statistical detector fitted - mean: {self.mean:.2f}, std: {self.std:.2f}")
            
        except Exception as e:
            logger.error(f"Error fitting statistical detector: {e}")
            self.is_fitted = False
    
    def predict(self, data: pd.DataFrame, metric_name: str = "value") -> List[bool]:
        """
        Predict anomalies using Z-score and IQR methods.
        
        Anomaly if EITHER:
        - Z-score exceeds threshold, OR
        - Value outside IQR bounds
        """
        try:
            values = data[metric_name].values
            
            if self.use_rolling_stats:
                # Use rolling statistics
                anomalies = []
                for i in range(len(values)):
                    if i < self.rolling_window:
                        # Use available data for initial points
                        window_values = values[:i+1]
                    else:
                        window_values = values[i-self.rolling_window+1:i+1]
                    
                    if len(window_values) < 2:
                        anomalies.append(False)
                        continue
                    
                    # Calculate statistics for this window
                    window_mean = np.mean(window_values)
                    window_std = np.std(window_values)
                    
                    if window_std == 0:
                        # No variance - check if value differs from mean
                        is_anomaly = values[i] != window_mean
                    else:
                        # Z-score method
                        z_score = abs((values[i] - window_mean) / window_std)
                        z_score_anomaly = z_score > self.z_score_threshold
                        
                        # IQR method
                        q1 = np.percentile(window_values, 25)
                        q3 = np.percentile(window_values, 75)
                        iqr = q3 - q1
                        lower_bound = q1 - self.iqr_multiplier * iqr
                        upper_bound = q3 + self.iqr_multiplier * iqr
                        iqr_anomaly = values[i] < lower_bound or values[i] > upper_bound
                        
                        is_anomaly = z_score_anomaly or iqr_anomaly
                    
                    anomalies.append(is_anomaly)
                
            else:
                # Use global statistics
                if not self.is_fitted:
                    self.fit(data, metric_name)
                    if not self.is_fitted:
                        return [False] * len(data)
                
                anomalies = []
                for value in values:
                    if np.isnan(value) or np.isinf(value):
                        anomalies.append(False)
                        continue
                    
                    # Z-score method
                    if self.std > 0:
                        z_score = abs((value - self.mean) / self.std)
                        z_score_anomaly = z_score > self.z_score_threshold
                    else:
                        z_score_anomaly = value != self.mean
                    
                    # IQR method
                    iqr = self.q3 - self.q1
                    lower_bound = self.q1 - self.iqr_multiplier * iqr
                    upper_bound = self.q3 + self.iqr_multiplier * iqr
                    iqr_anomaly = value < lower_bound or value > upper_bound
                    
                    is_anomaly = z_score_anomaly or iqr_anomaly
                    anomalies.append(is_anomaly)
            
            return anomalies
            
        except Exception as e:
            logger.error(f"Error in statistical prediction: {e}")
            return [False] * len(data)
    
    def get_confidence_scores(self, data: pd.DataFrame, metric_name: str = "value") -> List[float]:
        """
        Get confidence scores based on distance from thresholds.
        
        Higher distance from threshold = higher confidence
        """
        try:
            values = data[metric_name].values
            confidences = []
            
            if self.use_rolling_stats:
                for i in range(len(values)):
                    if i < self.rolling_window:
                        window_values = values[:i+1]
                    else:
                        window_values = values[i-self.rolling_window+1:i+1]
                    
                    if len(window_values) < 2:
                        confidences.append(0.0)
                        continue
                    
                    window_mean = np.mean(window_values)
                    window_std = np.std(window_values)
                    
                    if window_std == 0:
                        confidences.append(1.0 if values[i] != window_mean else 0.0)
                        continue
                    
                    # Calculate Z-score confidence
                    z_score = abs((values[i] - window_mean) / window_std)
                    z_confidence = min(1.0, z_score / self.z_score_threshold)
                    
                    # Calculate IQR confidence
                    q1 = np.percentile(window_values, 25)
                    q3 = np.percentile(window_values, 75)
                    iqr = q3 - q1
                    lower_bound = q1 - self.iqr_multiplier * iqr
                    upper_bound = q3 + self.iqr_multiplier * iqr
                    
                    if values[i] < lower_bound:
                        distance = (lower_bound - values[i]) / (iqr + 1e-6)
                    elif values[i] > upper_bound:
                        distance = (values[i] - upper_bound) / (iqr + 1e-6)
                    else:
                        distance = 0
                    
                    iqr_confidence = min(1.0, distance)
                    
                    # Use maximum confidence from both methods
                    confidence = max(z_confidence, iqr_confidence)
                    confidences.append(confidence)
            
            else:
                if not self.is_fitted:
                    return [0.0] * len(values)
                
                for value in values:
                    if np.isnan(value) or np.isinf(value):
                        confidences.append(0.0)
                        continue
                    
                    # Z-score confidence
                    if self.std > 0:
                        z_score = abs((value - self.mean) / self.std)
                        z_confidence = min(1.0, z_score / self.z_score_threshold)
                    else:
                        z_confidence = 1.0 if value != self.mean else 0.0
                    
                    # IQR confidence
                    iqr = self.q3 - self.q1
                    lower_bound = self.q1 - self.iqr_multiplier * iqr
                    upper_bound = self.q3 + self.iqr_multiplier * iqr
                    
                    if value < lower_bound:
                        distance = (lower_bound - value) / (iqr + 1e-6)
                    elif value > upper_bound:
                        distance = (value - upper_bound) / (iqr + 1e-6)
                    else:
                        distance = 0
                    
                    iqr_confidence = min(1.0, distance)
                    
                    confidence = max(z_confidence, iqr_confidence)
                    confidences.append(confidence)
            
            return confidences
            
        except Exception as e:
            logger.error(f"Error calculating statistical confidence: {e}")
            return [0.0] * len(data)

