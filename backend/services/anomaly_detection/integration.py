"""Integration with data ingestion layer for real-time anomaly detection."""
from typing import Dict, Any, Optional, Callable
import logging
import pandas as pd
from datetime import datetime

from backend.services.anomaly_detection.engine import AnomalyDetectionEngine, AnomalyResult
from backend.services.anomaly_detection.performance import PerformanceOptimizedEngine, stream_detect
from backend.services.streaming.kafka_consumer import KafkaConsumer
from backend.services.streaming.kafka_producer import KafkaProducer
from backend.utils.monitoring import DataQualityMonitor

logger = logging.getLogger(__name__)


class RealTimeAnomalyDetector:
    """
    Real-time anomaly detector integrated with data ingestion layer.
    
    Consumes metric streams from Kafka and detects anomalies in real-time.
    """
    
    def __init__(
        self,
        engine: Optional[AnomalyDetectionEngine] = None,
        kafka_consumer: Optional[KafkaConsumer] = None,
        kafka_producer: Optional[KafkaProducer] = None,
        alert_callback: Optional[Callable[[AnomalyResult], None]] = None
    ):
        """
        Initialize real-time anomaly detector.
        
        Args:
            engine: Anomaly detection engine (uses PerformanceOptimizedEngine by default)
            kafka_consumer: Kafka consumer for metric streams
            kafka_producer: Kafka producer for alert publishing
            alert_callback: Optional callback function for custom alert handling
        """
        self.engine = engine or PerformanceOptimizedEngine()
        self.kafka_consumer = kafka_consumer
        self.kafka_producer = kafka_producer
        self.alert_callback = alert_callback
        self.monitor = DataQualityMonitor()
        
        # Metrics buffer for windowed detection
        self.metric_buffer: Dict[str, pd.DataFrame] = {}
        self.buffer_window_size = 100  # Number of points for windowed detection
        
        logger.info("Initialized RealTimeAnomalyDetector")
    
    def process_metric_event(
        self,
        event: Dict[str, Any]
    ) -> Optional[AnomalyResult]:
        """
        Process a single metric event and detect anomalies.
        
        Args:
            event: Metric event from Kafka/webhook
            
        Returns:
            AnomalyResult if anomaly detected, None otherwise
        """
        try:
            # Extract metric information
            metric_name = event.get("metric_name", "value")
            metric_value = event.get("value")
            timestamp = event.get("timestamp", datetime.utcnow().isoformat())
            source = event.get("source", "unknown")
            
            if metric_value is None:
                logger.warning(f"No metric value in event: {event}")
                return None
            
            # Add to buffer
            if source not in self.metric_buffer:
                self.metric_buffer[source] = pd.DataFrame(columns=["timestamp", metric_name])
            
            new_row = pd.DataFrame({
                "timestamp": [pd.to_datetime(timestamp)],
                metric_name: [float(metric_value)]
            })
            
            self.metric_buffer[source] = pd.concat([
                self.metric_buffer[source],
                new_row
            ], ignore_index=True)
            
            # Keep buffer size manageable
            if len(self.metric_buffer[source]) > self.buffer_window_size:
                self.metric_buffer[source] = self.metric_buffer[source].tail(self.buffer_window_size)
            
            # Detect anomalies on recent window
            window_data = self.metric_buffer[source].tail(min(60, len(self.metric_buffer[source])))
            
            if len(window_data) < 10:
                # Need more data for reliable detection
                return None
            
            # Detect anomalies
            results = self.engine.detect(window_data, metric_name=metric_name)
            
            # Get latest result
            if results and results[-1].is_anomaly:
                anomaly_result = results[-1]
                
                # Record detection
                self.monitor.record_event_processed(
                    source=f"anomaly_detection_{source}",
                    status="anomaly_detected"
                )
                
                # Trigger alert
                self._trigger_alert(anomaly_result, source, metric_name)
                
                return anomaly_result
            
            return None
            
        except Exception as e:
            logger.error(f"Error processing metric event: {e}")
            self.monitor.record_event_processed(
                source="anomaly_detection",
                status="error"
            )
            return None
    
    def _trigger_alert(
        self,
        anomaly_result: AnomalyResult,
        source: str,
        metric_name: str
    ):
        """Trigger alert for detected anomaly."""
        try:
            # Create alert payload
            alert = {
                "alert_id": f"{source}_{metric_name}_{anomaly_result.timestamp}",
                "timestamp": datetime.utcnow().isoformat(),
                "source": source,
                "metric_name": metric_name,
                "severity": anomaly_result.severity,
                "confidence": anomaly_result.confidence,
                "metric_value": anomaly_result.metric_value,
                "model_votes": anomaly_result.model_votes,
                "is_anomaly": True
            }
            
            # Publish to Kafka if producer available
            if self.kafka_producer:
                self.kafka_producer.produce(
                    topic="anomaly_alerts",
                    value=alert,
                    key=alert["alert_id"],
                    source="anomaly_detector"
                )
                logger.info(f"Published anomaly alert: {alert['alert_id']}")
            
            # Call custom callback if provided
            if self.alert_callback:
                self.alert_callback(anomaly_result)
            
            # Log critical/high severity anomalies
            if anomaly_result.severity in ["critical", "high"]:
                logger.warning(
                    f"{anomaly_result.severity.upper()} ANOMALY DETECTED: "
                    f"{source}/{metric_name} - "
                    f"Value: {anomaly_result.metric_value}, "
                    f"Confidence: {anomaly_result.confidence:.1f}%"
                )
        
        except Exception as e:
            logger.error(f"Error triggering alert: {e}")
    
    def start_streaming_detection(
        self,
        topics: list,
        group_id: str = "anomaly_detector"
    ):
        """
        Start consuming from Kafka and detecting anomalies in real-time.
        
        Args:
            topics: List of Kafka topics to consume from
            group_id: Consumer group ID
        """
        if not self.kafka_consumer:
            raise ValueError("Kafka consumer not configured")
        
        logger.info(f"Starting real-time anomaly detection on topics: {topics}")
        
        def process_message(message):
            """Process message from Kafka."""
            self.process_metric_event(message)
            return True
        
        # Start consuming
        self.kafka_consumer.consume(
            process_func=process_message,
            batch_size=10,
            timeout=1.0
        )

