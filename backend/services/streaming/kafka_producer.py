"""Kafka producer with schema registry integration."""
from typing import Dict, Any, Optional, List
import logging
from confluent_kafka import Producer
from confluent_kafka.schema_registry import SchemaRegistryClient
from confluent_kafka.schema_registry.avro import AvroSerializer
from confluent_kafka.serialization import SerializationContext, MessageField
import json

from backend.config.settings import settings
from backend.utils.retry import exponential_backoff_retry
from backend.utils.monitoring import DataQualityMonitor

logger = logging.getLogger(__name__)


class KafkaProducer:
    """Kafka producer with schema registry and retry logic."""
    
    def __init__(
        self,
        bootstrap_servers: Optional[str] = None,
        schema_registry_url: Optional[str] = None,
        enable_idempotence: bool = True,
        max_in_flight_requests: int = 5,
        acks: str = "all"
    ):
        """
        Initialize Kafka producer.
        
        Args:
            bootstrap_servers: Kafka broker addresses
            schema_registry_url: Schema registry URL
            enable_idempotence: Enable idempotent producer for exactly-once semantics
            max_in_flight_requests: Maximum in-flight requests per connection
            acks: Number of acknowledgments required ('all' for durability)
        """
        self.bootstrap_servers = bootstrap_servers or settings.kafka_bootstrap_servers
        self.schema_registry_url = schema_registry_url or settings.kafka_schema_registry_url
        
        # Producer configuration for exactly-once semantics
        producer_config = {
            'bootstrap.servers': self.bootstrap_servers,
            'acks': acks,
            'enable.idempotence': enable_idempotence,
            'max.in.flight.requests.per.connection': max_in_flight_requests,
            'retries': 3,
            'compression.type': 'snappy',
            'max.request.size': 10485760  # 10MB
        }
        
        self.producer = Producer(producer_config)
        
        # Initialize schema registry client
        self.schema_registry_client = None
        self.serializers: Dict[str, AvroSerializer] = {}
        
        if self.schema_registry_url:
            try:
                self.schema_registry_client = SchemaRegistryClient({
                    'url': self.schema_registry_url
                })
                logger.info(f"Connected to schema registry at {self.schema_registry_url}")
            except Exception as e:
                logger.warning(f"Could not connect to schema registry: {e}")
        
        self.monitor = DataQualityMonitor()
    
    def _get_serializer(self, topic: str, schema: Optional[str] = None) -> Optional[AvroSerializer]:
        """Get or create Avro serializer for a topic."""
        if not self.schema_registry_client or not schema:
            return None
        
        if topic not in self.serializers:
            try:
                serializer = AvroSerializer(
                    schema_str=schema,
                    schema_registry_client=self.schema_registry_client
                )
                self.serializers[topic] = serializer
            except Exception as e:
                logger.error(f"Could not create serializer for {topic}: {e}")
                return None
        
        return self.serializers.get(topic)
    
    def _delivery_callback(self, err, msg, source: str = "unknown"):
        """Callback for message delivery confirmation."""
        if err:
            logger.error(f"Message delivery failed: {err}")
            self.monitor.record_event_processed(source, status="failed")
            self.monitor.record_data_quality_issue(source, issue_type="delivery_failure")
        else:
            logger.debug(f"Message delivered to {msg.topic()} [{msg.partition()}]")
            self.monitor.record_event_processed(source, status="success")
    
    @exponential_backoff_retry(
        max_retries=3,
        initial_delay=1.0,
        backoff_factor=2.0,
        exceptions=(Exception,)
    )
    def produce(
        self,
        topic: str,
        value: Dict[str, Any],
        key: Optional[str] = None,
        schema: Optional[str] = None,
        source: str = "unknown"
    ):
        """
        Produce a message to Kafka topic.
        
        Args:
            topic: Topic name
            value: Message value (dict)
            key: Message key (optional)
            schema: Avro schema string (optional)
            source: Source identifier for monitoring
        """
        try:
            serializer = self._get_serializer(topic, schema)
            
            if serializer:
                # Serialize with Avro
                serialized_value = serializer(
                    value,
                    SerializationContext(topic, MessageField.VALUE)
                )
            else:
                # Serialize as JSON
                serialized_value = json.dumps(value).encode('utf-8')
            
            # Produce message
            self.producer.produce(
                topic,
                value=serialized_value,
                key=key.encode('utf-8') if key else None,
                callback=lambda err, msg: self._delivery_callback(err, msg, source)
            )
            
            # Trigger delivery callbacks
            self.producer.poll(0)
            
        except Exception as e:
            logger.error(f"Error producing message to {topic}: {e}")
            self.monitor.record_event_processed(source, status="error")
            raise
    
    def flush(self, timeout: float = 10.0):
        """Flush pending messages."""
        self.producer.flush(timeout)
    
    def produce_batch(
        self,
        topic: str,
        messages: List[Dict[str, Any]],
        key_field: Optional[str] = None,
        schema: Optional[str] = None,
        source: str = "unknown"
    ):
        """
        Produce a batch of messages.
        
        Args:
            topic: Topic name
            messages: List of message dictionaries
            key_field: Field name to use as key (optional)
            schema: Avro schema string (optional)
            source: Source identifier for monitoring
        """
        for msg in messages:
            key = msg.get(key_field) if key_field else None
            self.produce(topic, msg, key=key, schema=schema, source=source)
        
        self.flush()

