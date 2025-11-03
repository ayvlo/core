"""Integration with anomaly detection system."""
from typing import Dict, List, Any, Optional
import logging
import pandas as pd
from datetime import datetime, timedelta

from backend.services.causal_inference.engine import CausalInferenceEngine, CausalExplanation
from backend.services.anomaly_detection.engine import AnomalyResult

logger = logging.getLogger(__name__)


class AnomalyCausalAnalyzer:
    """
    Analyzes anomalies and explains their causes using causal inference.
    
    Integrates anomaly detection with causal inference to answer:
    - WHAT happened? (Anomaly detection)
    - WHY did it happen? (Causal inference)
    """
    
    def __init__(
        self,
        causal_engine: Optional[CausalInferenceEngine] = None,
        context_window_size: int = 100,
        lookback_days: int = 7
    ):
        """
        Initialize anomaly causal analyzer.
        
        Args:
            causal_engine: Causal inference engine (creates new if None)
            context_window_size: Size of context window for causal analysis
            lookback_days: Number of days to look back for context data
        """
        self.causal_engine = causal_engine or CausalInferenceEngine()
        self.context_window_size = context_window_size
        self.lookback_days = lookback_days
        
        logger.info("Initialized AnomalyCausalAnalyzer")
    
    def analyze_anomaly(
        self,
        anomaly: AnomalyResult,
        context_data: Optional[pd.DataFrame] = None,
        treatment_variables: Optional[List[str]] = None
    ) -> CausalExplanation:
        """
        Analyze an anomaly and explain its causes.
        
        Args:
            anomaly: Detected anomaly
            context_data: Contextual data around the anomaly
            treatment_variables: Potential cause variables
            
        Returns:
            CausalExplanation with causes and explanation
        """
        logger.info(f"Analyzing anomaly: {anomaly.metric_name if hasattr(anomaly, 'metric_name') else 'unknown'}")
        
        # If no context data provided, extract from anomaly
        if context_data is None:
            context_data = self._extract_context_from_anomaly(anomaly)
        
        # If no treatment variables, identify from context
        if not treatment_variables:
            treatment_variables = self._identify_treatment_variables(context_data, anomaly)
        
        # Explain anomaly using causal inference
        causal_explanation = self.causal_engine.explain_anomaly(
            anomaly=anomaly,
            context_data=context_data,
            treatment_variables=treatment_variables,
            outcome_variable=getattr(anomaly, 'metric_name', 'value')
        )
        
        return causal_explanation
    
    def analyze_anomalies_batch(
        self,
        anomalies: List[AnomalyResult],
        context_data: pd.DataFrame
    ) -> List[CausalExplanation]:
        """
        Analyze multiple anomalies in batch.
        
        Args:
            anomalies: List of detected anomalies
            context_data: Contextual data for all anomalies
            
        Returns:
            List of CausalExplanation objects
        """
        explanations = []
        
        for anomaly in anomalies:
            try:
                explanation = self.analyze_anomaly(anomaly, context_data)
                explanations.append(explanation)
            except Exception as e:
                logger.error(f"Error analyzing anomaly: {e}")
                continue
        
        logger.info(f"Analyzed {len(explanations)} anomalies")
        
        return explanations
    
    def _extract_context_from_anomaly(
        self,
        anomaly: AnomalyResult
    ) -> pd.DataFrame:
        """
        Extract context data from anomaly.
        
        This is a placeholder - in production, this would fetch
        historical data from a database or streaming source.
        """
        # For now, create synthetic context data
        # In production, fetch from data source
        
        metric_name = getattr(anomaly, 'metric_name', 'value')
        timestamp = getattr(anomaly, 'timestamp', datetime.now())
        
        # Create context window
        timestamps = [
            timestamp - timedelta(hours=i)
            for i in range(self.context_window_size)
        ]
        
        # Fetch from database or streaming source
        try:
            from backend.config.settings import settings as app_settings
            import psycopg2
            from psycopg2.extras import RealDictCursor
            
            # Query historical data from database
            start_time = timestamps[-1]  # Oldest timestamp
            end_time = timestamps[0]     # Newest timestamp
            
            conn = psycopg2.connect(
                host=app_settings.source_db_host,
                port=app_settings.source_db_port,
                database=app_settings.source_db_name,
                user=app_settings.source_db_user,
                password=app_settings.source_db_password
            )
            
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            query = f"""
                SELECT timestamp, {metric_name}
                FROM metrics
                WHERE metric_name = %s
                AND timestamp BETWEEN %s AND %s
                ORDER BY timestamp DESC
                LIMIT {self.context_window_size}
            """
            cursor.execute(query, (metric_name, start_time, end_time))
            rows = cursor.fetchall()
            
            if rows:
                context_data = pd.DataFrame(rows)
                cursor.close()
                conn.close()
                logger.info(f"Fetched {len(context_data)} context data points from database")
                return context_data
            else:
                cursor.close()
                conn.close()
                logger.warning("No historical data found, using synthetic data")
        except Exception as e:
            logger.warning(f"Could not fetch context data from database: {e}. Using synthetic data")
        
        # Fallback: synthetic data if database fetch fails
        import numpy as np
        values = np.random.randn(self.context_window_size) * 10 + getattr(anomaly, 'metric_value', 0)
        
        context_data = pd.DataFrame({
            'timestamp': timestamps,
            metric_name: values
        })
        
        logger.warning("Using synthetic context data - database fetch failed")
        
        return context_data
    
    def _identify_treatment_variables(
        self,
        context_data: pd.DataFrame,
        anomaly: AnomalyResult
    ) -> List[str]:
        """
        Identify potential treatment variables from context data.
        
        Returns variables that are correlated with the anomaly metric.
        """
        metric_name = getattr(anomaly, 'metric_name', 'value')
        
        if metric_name not in context_data.columns:
            return []
        
        # Find variables correlated with anomaly metric
        correlations = []
        for col in context_data.columns:
            if col in [metric_name, 'timestamp']:
                continue
            
            if context_data[col].dtype in ['int64', 'float64']:
                try:
                    corr = context_data[[metric_name, col]].corr().iloc[0, 1]
                    if not pd.isna(corr) and abs(corr) > 0.1:
                        correlations.append((col, abs(corr)))
                except:
                    continue
        
        # Sort by correlation strength
        correlations.sort(key=lambda x: x[1], reverse=True)
        
        # Return top correlated variables as potential treatments
        treatment_variables = [var for var, _ in correlations[:5]]
        
        return treatment_variables


def explain_anomaly_with_causes(
    anomaly: AnomalyResult,
    context_data: pd.DataFrame
) -> str:
    """
    Convenience function to explain an anomaly.
    
    Args:
        anomaly: Detected anomaly
        context_data: Contextual data
        
    Returns:
        Human-readable explanation string
    """
    analyzer = AnomalyCausalAnalyzer()
    explanation = analyzer.analyze_anomaly(anomaly, context_data)
    return explanation.explanation

