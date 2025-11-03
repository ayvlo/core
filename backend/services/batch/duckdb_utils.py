"""DuckDB utilities for local processing and embedded analytics."""
from typing import Dict, Any, Optional, List
import logging
import duckdb
import pandas as pd
from pathlib import Path

from backend.config.settings import settings

logger = logging.getLogger(__name__)


class DuckDBManager:
    """Manager for DuckDB database operations."""
    
    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize DuckDB manager.
        
        Args:
            db_path: Path to DuckDB database file
        """
        self.db_path = db_path or settings.duckdb_path
        self._ensure_db_directory()
        self.conn = duckdb.connect(self.db_path)
        self._configure_connection()
    
    def _ensure_db_directory(self):
        """Ensure the database directory exists."""
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
    
    def _configure_connection(self):
        """Configure DuckDB connection settings."""
        # Enable Parquet extension for reading/writing Parquet files
        self.conn.execute("INSTALL parquet;")
        self.conn.execute("LOAD parquet;")
        
        # Performance settings
        self.conn.execute("SET threads TO 4;")
        self.conn.execute("SET memory_limit = '2GB';")
    
    def create_table_from_parquet(
        self,
        table_name: str,
        parquet_path: str,
        if_exists: str = "replace"
    ):
        """
        Create a table from a Parquet file.
        
        Args:
            table_name: Name of the table to create
            parquet_path: Path to Parquet file
            if_exists: What to do if table exists ('replace', 'append', 'fail')
        """
        if if_exists == "replace":
            self.conn.execute(f"DROP TABLE IF EXISTS {table_name};")
        
        self.conn.execute(
            f"CREATE TABLE {table_name} AS SELECT * FROM read_parquet('{parquet_path}');"
        )
        
        logger.info(f"Created table {table_name} from {parquet_path}")
    
    def create_table_from_dataframe(
        self,
        table_name: str,
        df: pd.DataFrame,
        if_exists: str = "replace"
    ):
        """
        Create a table from a pandas DataFrame.
        
        Args:
            table_name: Name of the table to create
            df: DataFrame to insert
            if_exists: What to do if table exists ('replace', 'append', 'fail')
        """
        if if_exists == "replace":
            self.conn.execute(f"DROP TABLE IF EXISTS {table_name};")
        
        self.conn.register(table_name, df)
        self.conn.execute(f"CREATE TABLE {table_name} AS SELECT * FROM {table_name};")
        
        logger.info(f"Created table {table_name} from DataFrame")
    
    def insert_dataframe(
        self,
        table_name: str,
        df: pd.DataFrame,
        if_exists: str = "append"
    ):
        """
        Insert DataFrame into existing table.
        
        Args:
            table_name: Name of the table
            df: DataFrame to insert
            if_exists: What to do if table exists ('append', 'replace', 'fail')
        """
        if if_exists == "replace":
            self.conn.execute(f"DROP TABLE IF EXISTS {table_name};")
            self.create_table_from_dataframe(table_name, df, if_exists="replace")
        else:
            self.conn.register("temp_df", df)
            self.conn.execute(f"INSERT INTO {table_name} SELECT * FROM temp_df;")
    
    def query(self, sql: str) -> pd.DataFrame:
        """
        Execute a SQL query and return results as DataFrame.
        
        Args:
            sql: SQL query string
            
        Returns:
            Results as pandas DataFrame
        """
        return self.conn.execute(sql).df()
    
    def export_to_parquet(
        self,
        table_name: str,
        output_path: str,
        partitions: Optional[List[str]] = None
    ):
        """
        Export table to Parquet file.
        
        Args:
            table_name: Name of the table to export
            output_path: Path for output Parquet file
            partitions: Optional list of columns to partition by
        """
        if partitions:
            partition_clause = ", ".join(partitions)
            self.conn.execute(
                f"COPY (SELECT * FROM {table_name}) TO '{output_path}' "
                f"(FORMAT PARQUET, PARTITION_BY ({partition_clause}));"
            )
        else:
            self.conn.execute(
                f"COPY (SELECT * FROM {table_name}) TO '{output_path}' (FORMAT PARQUET);"
            )
        
        logger.info(f"Exported {table_name} to {output_path}")
    
    def create_view(
        self,
        view_name: str,
        sql: str,
        if_exists: str = "replace"
    ):
        """
        Create a SQL view.
        
        Args:
            view_name: Name of the view
            sql: SQL query defining the view
            if_exists: What to do if view exists ('replace', 'fail')
        """
        if if_exists == "replace":
            self.conn.execute(f"DROP VIEW IF EXISTS {view_name};")
        
        self.conn.execute(f"CREATE VIEW {view_name} AS {sql};")
        logger.info(f"Created view {view_name}")
    
    def get_table_schema(self, table_name: str) -> pd.DataFrame:
        """Get schema information for a table."""
        return self.query(f"DESCRIBE {table_name};")
    
    def optimize_table(self, table_name: str):
        """Optimize table (vacuum, analyze)."""
        self.conn.execute(f"ANALYZE {table_name};")
        logger.info(f"Optimized table {table_name}")
    
    def close(self):
        """Close the database connection."""
        self.conn.close()
        logger.info("Closed DuckDB connection")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()

