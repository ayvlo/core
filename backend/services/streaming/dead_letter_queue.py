"""Dead letter queue for failed message processing."""
from typing import Dict, Any, Optional, List, Callable
import logging
import json
from datetime import datetime
from pathlib import Path
from confluent_kafka import Producer

from backend.config.settings import settings
from backend.utils.monitoring import DataQualityMonitor

logger = logging.getLogger(__name__)


class DeadLetterQueue:
    """Dead letter queue handler for failed messages."""
    
    def __init__(
        self,
        dlq_topic_prefix: str = "dlq_",
        storage_path: Optional[str] = None,
        use_kafka: bool = True
    ):
        """
        Initialize dead letter queue.
        
        Args:
            dlq_topic_prefix: Prefix for DLQ topic names
            storage_path: Path for file-based DLQ storage (if not using Kafka)
            use_kafka: Whether to use Kafka for DLQ storage
        """
        self.dlq_topic_prefix = dlq_topic_prefix
        self.use_kafka = use_kafka
        self.monitor = DataQualityMonitor()
        
        if use_kafka:
            # Initialize Kafka producer for DLQ
            from backend.services.streaming.kafka_producer import KafkaProducer
            self.kafka_producer = KafkaProducer()
        else:
            # File-based storage
            self.storage_path = Path(storage_path or "./data/dlq")
            self.storage_path.mkdir(parents=True, exist_ok=True)
    
    def send_to_dlq(
        self,
        topic: str,
        message: Dict[str, Any],
        error: str,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """
        Send a failed message to dead letter queue.
        
        Args:
            topic: Original topic name
            message: Failed message
            error: Error message
            metadata: Additional metadata (partition, offset, etc.)
        """
        dlq_topic = f"{self.dlq_topic_prefix}{topic}"
        
        dlq_message = {
            "original_topic": topic,
            "message": message,
            "error": error,
            "timestamp": datetime.utcnow().isoformat(),
            "metadata": metadata or {}
        }
        
        if self.use_kafka:
            try:
                self.kafka_producer.produce(
                    topic=dlq_topic,
                    value=dlq_message,
                    source="dlq"
                )
                self.kafka_producer.flush()
                logger.info(f"Sent message to DLQ topic {dlq_topic}")
            except Exception as e:
                logger.error(f"Failed to send to DLQ topic: {e}")
                # Fall back to file storage
                self._save_to_file(dlq_topic, dlq_message)
        else:
            self._save_to_file(dlq_topic, dlq_message)
        
        # Update metrics
        self.monitor.update_dlq_size(topic, self.get_dlq_size(topic))
        self.monitor.record_data_quality_issue(topic, issue_type="dlq_message")
    
    def _save_to_file(self, dlq_topic: str, message: Dict[str, Any]):
        """Save message to file-based DLQ."""
        try:
            topic_dir = self.storage_path / dlq_topic
            topic_dir.mkdir(parents=True, exist_ok=True)
            
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S_%f")
            file_path = topic_dir / f"{timestamp}.json"
            
            with open(file_path, 'w') as f:
                json.dump(message, f, indent=2, default=str)
            
            logger.info(f"Saved message to DLQ file {file_path}")
        except Exception as e:
            logger.error(f"Failed to save to DLQ file: {e}")
    
    def get_dlq_size(self, topic: str) -> int:
        """Get the size of DLQ for a topic."""
        if self.use_kafka:
            # In production, query Kafka for topic size
            # For now, return 0 as placeholder
            return 0
        else:
            dlq_topic_dir = self.storage_path / f"{self.dlq_topic_prefix}{topic}"
            if dlq_topic_dir.exists():
                return len(list(dlq_topic_dir.glob("*.json")))
            return 0
    
    def get_dlq_messages(
        self,
        topic: str,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get messages from DLQ for a topic."""
        messages = []
        
        if not self.use_kafka:
            dlq_topic_dir = self.storage_path / f"{self.dlq_topic_prefix}{topic}"
            if dlq_topic_dir.exists():
                files = sorted(dlq_topic_dir.glob("*.json"), reverse=True)[:limit]
                for file_path in files:
                    try:
                        with open(file_path, 'r') as f:
                            messages.append(json.load(f))
                    except Exception as e:
                        logger.error(f"Error reading DLQ file {file_path}: {e}")
        
        return messages
    
    def reprocess_dlq_message(
        self,
        dlq_message: Dict[str, Any],
        process_func: Callable[[Any], Any]
    ) -> bool:
        """
        Reprocess a message from DLQ.
        
        Args:
            dlq_message: Message from DLQ
            process_func: Function to process the message
            
        Returns:
            True if successful, False otherwise
        """
        try:
            original_message = dlq_message["message"]
            result = process_func(original_message)
            logger.info(f"Successfully reprocessed DLQ message")
            return True
        except Exception as e:
            logger.error(f"Failed to reprocess DLQ message: {e}")
            return False

