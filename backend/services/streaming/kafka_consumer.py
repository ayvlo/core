"""Kafka consumer with exactly-once processing and DLQ support."""
from typing import Dict, Any, Optional, Callable, List
import logging
from confluent_kafka import Consumer, KafkaError, KafkaException
from confluent_kafka.schema_registry import SchemaRegistryClient
from confluent_kafka.schema_registry.avro import AvroDeserializer
from confluent_kafka.serialization import SerializationContext, MessageField
import json

from backend.config.settings import settings
from backend.utils.exactly_once import ExactlyOnceProcessor
from backend.utils.monitoring import DataQualityMonitor
from backend.services.streaming.dead_letter_queue import DeadLetterQueue

logger = logging.getLogger(__name__)


class KafkaConsumer:
    """Kafka consumer with exactly-once processing and dead letter queue."""
    
    def __init__(
        self,
        topics: List[str],
        group_id: str,
        bootstrap_servers: Optional[str] = None,
        schema_registry_url: Optional[str] = None,
        enable_auto_commit: bool = False,  # Manual commit for exactly-once
        enable_exactly_once: bool = True
    ):
        """
        Initialize Kafka consumer.
        
        Args:
            topics: List of topics to subscribe to
            group_id: Consumer group ID
            bootstrap_servers: Kafka broker addresses
            schema_registry_url: Schema registry URL
            enable_auto_commit: Enable auto commit (set to False for exactly-once)
            enable_exactly_once: Enable exactly-once processing
        """
        self.topics = topics
        self.group_id = group_id
        self.bootstrap_servers = bootstrap_servers or settings.kafka_bootstrap_servers
        self.schema_registry_url = schema_registry_url or settings.kafka_schema_registry_url
        self.enable_exactly_once = enable_exactly_once
        
        # Consumer configuration
        consumer_config = {
            'bootstrap.servers': self.bootstrap_servers,
            'group.id': group_id,
            'auto.offset.reset': 'earliest',
            'enable.auto.commit': enable_auto_commit,
            'max.partition.fetch.bytes': 10485760,  # 10MB
            'session.timeout.ms': 30000,
            'max.poll.interval.ms': 300000
        }
        
        if enable_exactly_once:
            # Enable exactly-once semantics
            consumer_config['isolation.level'] = 'read_committed'
        
        self.consumer = Consumer(consumer_config)
        self.consumer.subscribe(topics)
        
        # Schema registry
        self.schema_registry_client = None
        self.deserializers: Dict[str, AvroDeserializer] = {}
        
        if self.schema_registry_url:
            try:
                self.schema_registry_client = SchemaRegistryClient({
                    'url': self.schema_registry_url
                })
                logger.info(f"Connected to schema registry at {self.schema_registry_url}")
            except Exception as e:
                logger.warning(f"Could not connect to schema registry: {e}")
        
        # Exactly-once processor
        self.exactly_once_processor = ExactlyOnceProcessor() if enable_exactly_once else None
        
        # Dead letter queue
        self.dlq = DeadLetterQueue()
        
        # Monitoring
        self.monitor = DataQualityMonitor()
        
        logger.info(f"Initialized Kafka consumer for group {group_id}, topics: {topics}")
    
    def _deserialize_message(
        self,
        topic: str,
        raw_value: bytes,
        schema: Optional[str] = None
    ) -> Dict[str, Any]:
        """Deserialize message value."""
        if schema and self.schema_registry_client:
            if topic not in self.deserializers:
                try:
                    deserializer = AvroDeserializer(
                        schema_str=schema,
                        schema_registry_client=self.schema_registry_client
                    )
                    self.deserializers[topic] = deserializer
                except Exception as e:
                    logger.error(f"Could not create deserializer for {topic}: {e}")
                    # Fall back to JSON
                    return json.loads(raw_value.decode('utf-8'))
            
            deserializer = self.deserializers.get(topic)
            if deserializer:
                return deserializer(
                    raw_value,
                    SerializationContext(topic, MessageField.VALUE)
                )
        
        # Default to JSON
        return json.loads(raw_value.decode('utf-8'))
    
    def consume(
        self,
        process_func: Callable[[Dict[str, Any]], Any],
        batch_size: int = 1,
        timeout: float = 1.0
    ):
        """
        Consume messages and process them.
        
        Args:
            process_func: Function to process each message
            batch_size: Number of messages to process in batch
            timeout: Timeout in seconds for polling
        """
        messages_processed = []
        
        try:
            while True:
                msg = self.consumer.poll(timeout)
                
                if msg is None:
                    continue
                
                if msg.error():
                    if msg.error().code() == KafkaError._PARTITION_EOF:
                        logger.debug(f"Reached end of partition {msg.partition()}")
                    else:
                        logger.error(f"Consumer error: {msg.error()}")
                    continue
                
                try:
                    # Deserialize message
                    value = self._deserialize_message(msg.topic(), msg.value())
                    
                    # Process with exactly-once guarantee
                    if self.enable_exactly_once and self.exactly_once_processor:
                        result = self.exactly_once_processor.process_once(
                            message=value,
                            process_func=process_func
                        )
                    else:
                        result = process_func(value)
                    
                    if result is not None:
                        messages_processed.append(msg)
                        
                        # Commit after batch
                        if len(messages_processed) >= batch_size:
                            self._commit_messages(messages_processed)
                            messages_processed = []
                    
                    self.monitor.record_event_processed(
                        source=msg.topic(),
                        status="success"
                    )
                    
                except Exception as e:
                    logger.error(f"Error processing message: {e}")
                    self.monitor.record_event_processed(
                        source=msg.topic(),
                        status="error"
                    )
                    
                    # Send to dead letter queue
                    self.dlq.send_to_dlq(
                        topic=msg.topic(),
                        message=value,
                        error=str(e),
                        metadata={
                            "partition": msg.partition(),
                            "offset": msg.offset(),
                            "key": msg.key().decode('utf-8') if msg.key() else None
                        }
                    )
                    
                    # Commit even failed messages to avoid reprocessing
                    if not self.enable_exactly_once:
                        self.consumer.commit(message=msg)
        
        except KeyboardInterrupt:
            logger.info("Consumer interrupted")
        finally:
            # Commit remaining messages
            if messages_processed:
                self._commit_messages(messages_processed)
            self.consumer.close()
    
    def _commit_messages(self, messages: List):
        """Commit a batch of messages."""
        if messages:
            self.consumer.commit(asynchronous=False)
            logger.debug(f"Committed {len(messages)} messages")

