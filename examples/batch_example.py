"""Example usage of batch processing components."""
import logging
import pandas as pd
from batch.duckdb_utils import DuckDBManager
from batch.storage_utils import ParquetExporter, S3ParquetStorage
from utils.high_water_mark import HighWaterMarkManager
from utils.validation import DataValidator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def example_duckdb_usage():
    """Example: Use DuckDB for local processing."""
    with DuckDBManager() as db:
        # Create sample data
        df = pd.DataFrame({
            "id": [1, 2, 3],
            "name": ["Alice", "Bob", "Charlie"],
            "value": [100, 200, 300]
        })
        
        # Create table
        db.create_table_from_dataframe("sample_table", df)
        
        # Query data
        result = db.query("SELECT * FROM sample_table WHERE value > 150")
        logger.info(f"Query result:\n{result}")
        
        # Export to Parquet
        db.export_to_parquet("sample_table", "./data/sample_table.parquet")


def example_incremental_load():
    """Example: Incremental loading with high-water marks."""
    hwm_manager = HighWaterMarkManager()
    
    # Get high water mark
    source = "postgresql"
    table = "customers"
    hwm = hwm_manager.get_high_water_mark(source, table)
    
    logger.info(f"High water mark for {source}.{table}: {hwm}")
    
    # Build incremental query
    query = hwm_manager.get_incremental_query(source, table)
    logger.info(f"Incremental query: SELECT * FROM {table} {query}")
    
    # After processing, update high water mark
    new_hwm = "2024-01-15 10:30:00"
    hwm_manager.update_high_water_mark(source, table, new_hwm)
    logger.info(f"Updated high water mark to {new_hwm}")


def example_parquet_export():
    """Example: Export data to Parquet."""
    exporter = ParquetExporter()
    
    # Sample data
    df = pd.DataFrame({
        "date": pd.date_range("2024-01-01", periods=100, freq="D"),
        "category": ["A", "B", "C"] * 33 + ["A"],
        "value": range(100)
    })
    
    # Export with partitioning
    exporter.export_dataframe(
        df,
        table_name="events",
        partition_cols=["date"]
    )


def example_data_validation():
    """Example: Validate data with Great Expectations."""
    validator = DataValidator()
    
    # Sample data
    df = pd.DataFrame({
        "id": [1, 2, 3],
        "name": ["Alice", "Bob", "Charlie"],
        "email": ["alice@example.com", "bob@example.com", "charlie@example.com"],
        "age": [25, 30, 35]
    })
    
    # Validate
    result = validator.validate_dataframe(df)
    
    if result.get("success"):
        logger.info("Data validation passed")
    else:
        logger.warning(f"Data validation issues: {result}")


if __name__ == "__main__":
    example_duckdb_usage()
    example_incremental_load()
    example_parquet_export()
    example_data_validation()

