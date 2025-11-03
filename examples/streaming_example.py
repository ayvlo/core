"""Example usage of streaming components."""
import logging
from streaming.kafka_producer import KafkaProducer
from streaming.kafka_consumer import KafkaConsumer
from streaming.webhook_listener import WebhookListener
from streaming.cdc_handler import PostgreSQLCDCHandler
from utils.monitoring import DataQualityMonitor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def example_kafka_producer():
    """Example: Produce messages to Kafka."""
    producer = KafkaProducer()
    
    # Example message
    message = {
        "id": "123",
        "event_type": "customer.created",
        "timestamp": "2024-01-01T00:00:00Z",
        "data": {
            "customer_id": "cust_123",
            "name": "John Doe",
            "email": "john@example.com"
        }
    }
    
    # Produce to Kafka
    producer.produce(
        topic="events",
        value=message,
        key=message["id"],
        source="example"
    )
    
    producer.flush()
    logger.info("Produced message to Kafka")


def example_kafka_consumer():
    """Example: Consume messages from Kafka."""
    
    def process_message(message):
        """Process a consumed message."""
        logger.info(f"Processing message: {message}")
        # Your processing logic here
        return True
    
    consumer = KafkaConsumer(
        topics=["events"],
        group_id="example_consumer_group"
    )
    
    # Start consuming
    consumer.consume(process_func=process_message, batch_size=10)


def example_webhook_listener():
    """Example: Run webhook listener server."""
    listener = WebhookListener()
    
    # Run webhook server
    listener.run(host="0.0.0.0", port=8001)


def example_cdc_handler():
    """Example: Handle CDC events."""
    handler = PostgreSQLCDCHandler()
    
    # Example CDC event (from Debezium)
    cdc_event = {
        "op": "c",  # create
        "after": {
            "id": 123,
            "name": "John Doe",
            "email": "john@example.com"
        },
        "source": {
            "connector": "postgresql",
            "name": "postgres",
            "db": "source_db",
            "table": "customers"
        },
        "ts_ms": 1704067200000
    }
    
    handler.process_change_event(cdc_event, source_table="customers")


if __name__ == "__main__":
    # Run examples
    example_kafka_producer()
    # example_kafka_consumer()
    # example_webhook_listener()
    # example_cdc_handler()

