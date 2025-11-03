"""Real-time data quality monitoring."""
from typing import Dict, Any, Optional
import logging
from datetime import datetime
from prometheus_client import Counter, Histogram, Gauge, start_http_server
import json

logger = logging.getLogger(__name__)

# Prometheus metrics
events_processed_total = Counter(
    'events_processed_total',
    'Total number of events processed',
    ['source', 'status']
)

events_processing_duration = Histogram(
    'events_processing_duration_seconds',
    'Time spent processing events',
    ['source']
)

data_quality_issues = Counter(
    'data_quality_issues_total',
    'Total number of data quality issues',
    ['source', 'issue_type']
)

high_water_mark = Gauge(
    'high_water_mark',
    'High water mark for incremental loading',
    ['source', 'table']
)

dead_letter_queue_size = Gauge(
    'dead_letter_queue_size',
    'Size of dead letter queue',
    ['topic']
)


class DataQualityMonitor:
    """Real-time data quality monitoring."""
    
    def __init__(self, prometheus_port: int = 9090):
        """Initialize monitoring with Prometheus metrics."""
        self.prometheus_port = prometheus_port
        self._start_metrics_server()
    
    def _start_metrics_server(self):
        """Start Prometheus metrics HTTP server."""
        try:
            start_http_server(self.prometheus_port)
            logger.info(f"Started Prometheus metrics server on port {self.prometheus_port}")
        except Exception as e:
            logger.warning(f"Could not start metrics server: {e}")
    
    def record_event_processed(
        self,
        source: str,
        status: str = "success",
        duration: Optional[float] = None
    ):
        """Record an event processing."""
        events_processed_total.labels(source=source, status=status).inc()
        
        if duration is not None:
            events_processing_duration.labels(source=source).observe(duration)
    
    def record_data_quality_issue(
        self,
        source: str,
        issue_type: str,
        details: Optional[Dict[str, Any]] = None
    ):
        """Record a data quality issue."""
        data_quality_issues.labels(source=source, issue_type=issue_type).inc()
        
        logger.warning(
            f"Data quality issue detected - Source: {source}, "
            f"Type: {issue_type}, Details: {json.dumps(details or {})}"
        )
    
    def update_high_water_mark(
        self,
        source: str,
        table: str,
        value: float
    ):
        """Update high water mark for incremental loading."""
        high_water_mark.labels(source=source, table=table).set(value)
    
    def update_dlq_size(
        self,
        topic: str,
        size: int
    ):
        """Update dead letter queue size."""
        dead_letter_queue_size.labels(topic=topic).set(size)
    
    def get_metrics_summary(self) -> Dict[str, Any]:
        """Get summary of current metrics."""
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "metrics": {
                "events_processed": {
                    "description": "Total events processed by source and status"
                },
                "processing_duration": {
                    "description": "Event processing duration histogram"
                },
                "data_quality_issues": {
                    "description": "Data quality issues by source and type"
                },
                "high_water_marks": {
                    "description": "High water marks for incremental loading"
                },
                "dlq_sizes": {
                    "description": "Dead letter queue sizes by topic"
                }
            }
        }

