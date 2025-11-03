"""Base class for anomaly detectors."""
from abc import ABC, abstractmethod
from typing import List, Dict, Any
import pandas as pd
import numpy as np


class BaseDetector(ABC):
    """Base class for all anomaly detectors."""
    
    @abstractmethod
    def predict(self, data: pd.DataFrame, metric_name: str = "value") -> List[bool]:
        """
        Predict anomalies in the data.
        
        Args:
            data: DataFrame with metric values
            metric_name: Name of the metric column
            
        Returns:
            List of boolean values (True = anomaly, False = normal)
        """
        pass
    
    @abstractmethod
    def get_confidence_scores(self, data: pd.DataFrame, metric_name: str = "value") -> List[float]:
        """
        Get confidence scores for predictions (0.0 to 1.0).
        
        Args:
            data: DataFrame with metric values
            metric_name: Name of the metric column
            
        Returns:
            List of confidence scores (0.0 to 1.0)
        """
        pass
    
    def fit(self, data: pd.DataFrame, metric_name: str = "value"):
        """
        Train/fit the model on historical data.
        
        Args:
            data: Historical training data
            metric_name: Name of the metric column
        """
        pass  # Optional - not all models require training

