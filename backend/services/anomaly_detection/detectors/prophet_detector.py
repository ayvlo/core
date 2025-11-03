"""Facebook Prophet detector for time series anomaly detection."""
from typing import List, Optional
import logging
import pandas as pd
import numpy as np
from prophet import Prophet
from prophet.plot import add_changepoints_to_plot

from backend.services.anomaly_detection.detectors.base_detector import BaseDetector

logger = logging.getLogger(__name__)


class ProphetDetector(BaseDetector):
    """
    Prophet detector for seasonal patterns (daily, weekly, monthly MRR cycles).
    
    Facebook Prophet is ideal for detecting anomalies in time series with:
    - Strong seasonality patterns
    - Trend changes
    - Holiday effects
    - Growth trends
    """
    
    def __init__(
        self,
        seasonality_mode: str = "multiplicative",
        yearly_seasonality: bool = True,
        weekly_seasonality: bool = True,
        daily_seasonality: bool = True,
        changepoint_prior_scale: float = 0.05,
        interval_width: float = 0.95
    ):
        """
        Initialize Prophet detector.
        
        Args:
            seasonality_mode: 'additive' or 'multiplicative'
            yearly_seasonality: Enable yearly seasonality
            weekly_seasonality: Enable weekly seasonality
            daily_seasonality: Enable daily seasonality
            changepoint_prior_scale: Controls flexibility of trend changes
            interval_width: Width of uncertainty intervals
        """
        self.model: Optional[Prophet] = None
        self.seasonality_mode = seasonality_mode
        self.yearly_seasonality = yearly_seasonality
        self.weekly_seasonality = weekly_seasonality
        self.daily_seasonality = daily_seasonality
        self.changepoint_prior_scale = changepoint_prior_scale
        self.interval_width = interval_width
        self.is_fitted = False
    
    def fit(self, data: pd.DataFrame, metric_name: str = "value"):
        """Fit Prophet model on historical data."""
        try:
            # Prepare data for Prophet (requires 'ds' and 'y' columns)
            prophet_data = pd.DataFrame({
                'ds': pd.to_datetime(data.get('timestamp', data.index)),
                'y': data[metric_name].values
            })
            
            # Remove any infinite or NaN values
            prophet_data = prophet_data.replace([np.inf, -np.inf], np.nan).dropna()
            
            if len(prophet_data) < 10:
                logger.warning("Insufficient data for Prophet (need at least 10 points)")
                return
            
            # Initialize and fit Prophet model
            self.model = Prophet(
                seasonality_mode=self.seasonality_mode,
                yearly_seasonality=self.yearly_seasonality,
                weekly_seasonality=self.weekly_seasonality,
                daily_seasonality=self.daily_seasonality,
                changepoint_prior_scale=self.changepoint_prior_scale,
                interval_width=self.interval_width
            )
            
            self.model.fit(prophet_data)
            self.is_fitted = True
            
            logger.info(f"Prophet model fitted on {len(prophet_data)} data points")
            
        except Exception as e:
            logger.error(f"Error fitting Prophet model: {e}")
            self.is_fitted = False
    
    def predict(self, data: pd.DataFrame, metric_name: str = "value") -> List[bool]:
        """
        Predict anomalies using Prophet forecast intervals.
        
        Anomaly = value outside the prediction interval
        """
        if not self.is_fitted or self.model is None:
            # Auto-fit if not already fitted (using provided data)
            self.fit(data, metric_name)
            if not self.is_fitted:
                # Fallback: return all False if model can't be fitted
                return [False] * len(data)
        
        try:
            # Prepare data for Prophet
            prophet_data = pd.DataFrame({
                'ds': pd.to_datetime(data.get('timestamp', data.index))
            })
            
            # Get forecast
            forecast = self.model.predict(prophet_data)
            
            # Get actual values
            actual_values = data[metric_name].values
            
            # Check if values are outside prediction interval
            lower_bound = forecast['yhat_lower'].values
            upper_bound = forecast['yhat_upper'].values
            
            anomalies = []
            for i in range(len(actual_values)):
                is_anomaly = actual_values[i] < lower_bound[i] or actual_values[i] > upper_bound[i]
                anomalies.append(is_anomaly)
            
            return anomalies
            
        except Exception as e:
            logger.error(f"Error in Prophet prediction: {e}")
            return [False] * len(data)
    
    def get_confidence_scores(self, data: pd.DataFrame, metric_name: str = "value") -> List[float]:
        """
        Get confidence scores based on distance from prediction interval bounds.
        
        Higher distance = higher confidence in anomaly
        """
        if not self.is_fitted or self.model is None:
            return [0.0] * len(data)
        
        try:
            # Prepare data
            prophet_data = pd.DataFrame({
                'ds': pd.to_datetime(data.get('timestamp', data.index))
            })
            
            # Get forecast
            forecast = self.model.predict(prophet_data)
            
            # Get actual values
            actual_values = data[metric_name].values
            
            # Get prediction intervals
            lower_bound = forecast['yhat_lower'].values
            upper_bound = forecast['yhat_upper'].values
            predicted = forecast['yhat'].values
            
            confidences = []
            for i in range(len(actual_values)):
                actual = actual_values[i]
                pred = predicted[i]
                lower = lower_bound[i]
                upper = upper_bound[i]
                
                # Calculate confidence based on how far outside the interval
                if actual < lower:
                    # Below lower bound
                    distance = (lower - actual) / (pred - lower + 1e-6)
                    confidence = min(0.5 + distance * 0.5, 1.0)
                elif actual > upper:
                    # Above upper bound
                    distance = (actual - upper) / (actual - pred + 1e-6)
                    confidence = min(0.5 + distance * 0.5, 1.0)
                else:
                    # Within interval - lower confidence for anomaly
                    # Normalize distance from center
                    center = (lower + upper) / 2
                    interval_width = upper - lower
                    distance_from_center = abs(actual - center) / (interval_width + 1e-6)
                    confidence = max(0.0, 0.5 - distance_from_center * 0.5)
                
                confidences.append(confidence)
            
            return confidences
            
        except Exception as e:
            logger.error(f"Error calculating Prophet confidence: {e}")
            return [0.0] * len(data)

