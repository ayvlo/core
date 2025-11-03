"""Configuration settings for the data ingestion layer."""
from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Kafka Configuration
    kafka_bootstrap_servers: str = "localhost:9092"
    kafka_schema_registry_url: str = "http://localhost:8081"
    redpanda_broker: str = "localhost:19092"
    kafka_num_partitions: int = 10
    kafka_replication_factor: int = 1
    
    # Database Configuration
    source_db_host: str = "localhost"
    source_db_port: int = 5432
    source_db_name: str = "source_db"
    source_db_user: str = "postgres"
    source_db_password: str = "postgres"
    
    # S3 Configuration
    s3_bucket: Optional[str] = None
    s3_region: str = "us-east-1"
    aws_access_key_id: Optional[str] = None
    aws_secret_access_key: Optional[str] = None
    
    # API Keys
    stripe_api_key: Optional[str] = None
    hubspot_api_key: Optional[str] = None
    
    # Webhook Configuration
    webhook_port: int = 8001
    webhook_secret: Optional[str] = None
    
    # DuckDB
    duckdb_path: str = "./data/analytics.duckdb"
    
    # Monitoring
    prometheus_port: int = 9090
    
    # Processing Configuration
    batch_size: int = 1000
    max_retries: int = 3
    retry_backoff_factor: float = 2.0
    retry_initial_delay: float = 1.0
    
    # Data Quality
    enable_data_validation: bool = True
    great_expectations_context_root: str = "./great_expectations"
    
    # LLM Configuration
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    
    # Vector Database
    pinecone_api_key: Optional[str] = None
    pinecone_environment: str = "us-east-1"
    pinecone_index_name: str = "nl2sql-schema"
    
    # Redis
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    
    # MLflow
    mlflow_tracking_uri: Optional[str] = None
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()

