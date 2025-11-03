"""Storage utilities for Parquet files and cold storage."""
from typing import Dict, Any, Optional, List
import logging
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from pathlib import Path
import boto3
from botocore.exceptions import ClientError

from backend.config.settings import settings

logger = logging.getLogger(__name__)


class ParquetExporter:
    """Export data to Parquet format for cold storage."""
    
    def __init__(
        self,
        output_path: Optional[str] = None,
        compression: str = "snappy",
        partition_cols: Optional[List[str]] = None
    ):
        """
        Initialize Parquet exporter.
        
        Args:
            output_path: Base path for output files
            compression: Compression codec ('snappy', 'gzip', 'brotli', etc.)
            partition_cols: Columns to partition by
        """
        self.output_path = Path(output_path or "./data/parquet")
        self.output_path.mkdir(parents=True, exist_ok=True)
        self.compression = compression
        self.partition_cols = partition_cols or []
    
    def export_dataframe(
        self,
        df: pd.DataFrame,
        table_name: str,
        partition_cols: Optional[List[str]] = None,
        overwrite: bool = True
    ) -> str:
        """
        Export DataFrame to Parquet format.
        
        Args:
            df: DataFrame to export
            table_name: Name of the table/dataset
            partition_cols: Columns to partition by (overrides default)
            overwrite: Whether to overwrite existing files
            
        Returns:
            Path to exported Parquet file(s)
        """
        output_dir = self.output_path / table_name
        
        if overwrite and output_dir.exists():
            import shutil
            shutil.rmtree(output_dir)
        
        output_dir.mkdir(parents=True, exist_ok=True)
        
        partition_cols = partition_cols or self.partition_cols
        
        if partition_cols:
            # Partitioned write
            pq.write_to_dataset(
                pa.Table.from_pandas(df),
                root_path=str(output_dir),
                partition_cols=partition_cols,
                compression=self.compression,
                write_statistics=True
            )
            logger.info(
                f"Exported {table_name} to partitioned Parquet "
                f"in {output_dir} (partitioned by {partition_cols})"
            )
        else:
            # Single file write
            output_file = output_dir / f"{table_name}.parquet"
            table = pa.Table.from_pandas(df)
            pq.write_table(
                table,
                output_file,
                compression=self.compression,
                write_statistics=True
            )
            logger.info(f"Exported {table_name} to {output_file}")
        
        return str(output_dir)
    
    def read_parquet(
        self,
        path: str,
        filters: Optional[List[tuple]] = None
    ) -> pd.DataFrame:
        """
        Read Parquet file(s) into DataFrame.
        
        Args:
            path: Path to Parquet file or directory
            filters: Optional filters for partitioned reads
                    e.g., [('year', '=', 2024), ('month', '=', 1)]
            
        Returns:
            DataFrame
        """
        if Path(path).is_dir():
            # Read partitioned dataset
            dataset = pq.ParquetDataset(path, filters=filters)
            table = dataset.read()
        else:
            # Read single file
            table = pq.read_table(path, filters=filters)
        
        return table.to_pandas()


class S3ParquetStorage:
    """Store Parquet files in S3 for cold storage."""
    
    def __init__(
        self,
        bucket: Optional[str] = None,
        region: Optional[str] = None,
        aws_access_key_id: Optional[str] = None,
        aws_secret_access_key: Optional[str] = None
    ):
        """
        Initialize S3 storage for Parquet files.
        
        Args:
            bucket: S3 bucket name
            region: AWS region
            aws_access_key_id: AWS access key ID
            aws_secret_access_key: AWS secret access key
        """
        self.bucket = bucket or settings.s3_bucket
        self.region = region or settings.s3_region
        
        if not self.bucket:
            raise ValueError("S3 bucket name is required")
        
        # Initialize S3 client
        s3_kwargs = {}
        if aws_access_key_id:
            s3_kwargs['aws_access_key_id'] = aws_access_key_id
        if aws_secret_access_key:
            s3_kwargs['aws_secret_access_key'] = aws_secret_access_key
        if self.region:
            s3_kwargs['region_name'] = self.region
        
        self.s3_client = boto3.client('s3', **s3_kwargs)
        
        # Initialize S3 filesystem for pyarrow
        import s3fs
        self.fs = s3fs.S3FileSystem(
            key=aws_access_key_id or settings.aws_access_key_id,
            secret=aws_secret_access_key or settings.aws_secret_access_key
        )
    
    def upload_parquet(
        self,
        df: pd.DataFrame,
        s3_path: str,
        partition_cols: Optional[List[str]] = None,
        compression: str = "snappy"
    ):
        """
        Upload DataFrame as Parquet to S3.
        
        Args:
            df: DataFrame to upload
            s3_path: S3 path (e.g., 's3://bucket/path/to/file')
            partition_cols: Columns to partition by
            compression: Compression codec
        """
        if not s3_path.startswith('s3://'):
            s3_path = f"s3://{self.bucket}/{s3_path}"
        
        table = pa.Table.from_pandas(df)
        
        if partition_cols:
            pq.write_to_dataset(
                table,
                root_path=s3_path,
                filesystem=self.fs,
                partition_cols=partition_cols,
                compression=compression
            )
        else:
            pq.write_table(
                table,
                s3_path,
                filesystem=self.fs,
                compression=compression
            )
        
        logger.info(f"Uploaded Parquet to {s3_path}")
    
    def download_parquet(
        self,
        s3_path: str,
        filters: Optional[List[tuple]] = None
    ) -> pd.DataFrame:
        """
        Download Parquet file(s) from S3.
        
        Args:
            s3_path: S3 path to Parquet file or directory
            filters: Optional filters for partitioned reads
            
        Returns:
            DataFrame
        """
        if not s3_path.startswith('s3://'):
            s3_path = f"s3://{self.bucket}/{s3_path}"
        
        dataset = pq.ParquetDataset(s3_path, filesystem=self.fs, filters=filters)
        table = dataset.read()
        
        logger.info(f"Downloaded Parquet from {s3_path}")
        return table.to_pandas()
    
    def list_parquet_files(
        self,
        prefix: str
    ) -> List[str]:
        """
        List Parquet files in S3.
        
        Args:
            prefix: S3 prefix to search
            
        Returns:
            List of S3 paths
        """
        if not prefix.startswith('s3://'):
            prefix = f"s3://{self.bucket}/{prefix}"
        
        files = []
        for file_path in self.fs.glob(f"{prefix}/**/*.parquet"):
            files.append(file_path)
        
        return files

