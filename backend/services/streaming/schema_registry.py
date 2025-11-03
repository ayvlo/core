"""Schema registry integration for data contracts."""
from typing import Dict, Any, Optional, List
import logging
from confluent_kafka.schema_registry import SchemaRegistryClient
from confluent_kafka.schema_registry import Schema
from confluent_kafka.schema_registry.avro import AvroSerializer, AvroDeserializer
import json

from backend.config.settings import settings

logger = logging.getLogger(__name__)


class SchemaRegistryManager:
    """Manager for schema registry operations."""
    
    def __init__(self, schema_registry_url: Optional[str] = None):
        """
        Initialize schema registry manager.
        
        Args:
            schema_registry_url: Schema registry URL
        """
        self.schema_registry_url = schema_registry_url or settings.kafka_schema_registry_url
        
        try:
            self.client = SchemaRegistryClient({
                'url': self.schema_registry_url
            })
            logger.info(f"Connected to schema registry at {self.schema_registry_url}")
        except Exception as e:
            logger.error(f"Failed to connect to schema registry: {e}")
            raise
    
    def register_schema(
        self,
        subject: str,
        schema_str: str,
        schema_type: str = "AVRO"
    ) -> int:
        """
        Register a schema for a subject.
        
        Args:
            subject: Subject name (typically topic-name-value or topic-name-key)
            schema_str: Avro schema string
            schema_type: Schema type (AVRO, JSON, PROTOBUF)
            
        Returns:
            Schema ID
        """
        try:
            schema = Schema(schema_str, schema_type=schema_type)
            schema_id = self.client.register_schema(subject, schema)
            logger.info(f"Registered schema for subject {subject} with ID {schema_id}")
            return schema_id
        except Exception as e:
            logger.error(f"Failed to register schema for {subject}: {e}")
            raise
    
    def get_schema(self, subject: str, version: Optional[int] = None) -> Schema:
        """
        Get schema for a subject.
        
        Args:
            subject: Subject name
            version: Schema version (None for latest)
            
        Returns:
            Schema object
        """
        try:
            if version:
                schema = self.client.get_version(subject, version)
            else:
                schema = self.client.get_latest_version(subject)
            
            logger.debug(f"Retrieved schema for subject {subject}")
            return schema
        except Exception as e:
            logger.error(f"Failed to get schema for {subject}: {e}")
            raise
    
    def get_schema_by_id(self, schema_id: int) -> Schema:
        """
        Get schema by ID.
        
        Args:
            schema_id: Schema ID
            
        Returns:
            Schema object
        """
        try:
            schema = self.client.get_schema(schema_id)
            return schema
        except Exception as e:
            logger.error(f"Failed to get schema by ID {schema_id}: {e}")
            raise
    
    def get_serializer(self, subject: str) -> AvroSerializer:
        """
        Get Avro serializer for a subject.
        
        Args:
            subject: Subject name
            
        Returns:
            AvroSerializer
        """
        schema = self.get_schema(subject)
        serializer = AvroSerializer(
            schema_str=schema.schema_str,
            schema_registry_client=self.client
        )
        return serializer
    
    def get_deserializer(self, subject: str) -> AvroDeserializer:
        """
        Get Avro deserializer for a subject.
        
        Args:
            subject: Subject name
            
        Returns:
            AvroDeserializer
        """
        schema = self.get_schema(subject)
        deserializer = AvroDeserializer(
            schema_str=schema.schema_str,
            schema_registry_client=self.client
        )
        return deserializer
    
    def delete_schema(self, subject: str, version: Optional[int] = None):
        """
        Delete schema version.
        
        Args:
            subject: Subject name
            version: Schema version (None for all versions)
        """
        try:
            if version:
                self.client.delete_version(subject, version)
                logger.info(f"Deleted version {version} of subject {subject}")
            else:
                self.client.delete_subject(subject)
                logger.info(f"Deleted subject {subject}")
        except Exception as e:
            logger.error(f"Failed to delete schema: {e}")
            raise
    
    def list_subjects(self) -> List[str]:
        """List all subjects in the schema registry."""
        try:
            subjects = self.client.get_subjects()
            return subjects
        except Exception as e:
            logger.error(f"Failed to list subjects: {e}")
            return []


def create_avro_schema(record_name: str, fields: List[Dict[str, Any]]) -> str:
    """
    Create an Avro schema string from field definitions.
    
    Args:
        record_name: Name of the Avro record
        fields: List of field definitions
                e.g., [{"name": "id", "type": "string"}, {"name": "value", "type": "int"}]
        
    Returns:
        Avro schema string
    """
    schema = {
        "type": "record",
        "name": record_name,
        "namespace": "com.dataingestion",
        "fields": fields
    }
    return json.dumps(schema, indent=2)

