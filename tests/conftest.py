"""Pytest configuration and shared fixtures."""
import pytest
from typing import Generator
import pandas as pd
from datetime import datetime, timedelta
import numpy as np


@pytest.fixture
def sample_metric_stream() -> pd.DataFrame:
    """
    Generate sample time series data for testing.
    
    Returns:
        DataFrame with timestamp and value columns
    """
    start_date = datetime.now() - timedelta(days=30)
    timestamps = pd.date_range(start=start_date, periods=1000, freq='H')
    
    # Generate data with some anomalies
    values = []
    for i in range(1000):
        # Base trend with seasonality
        value = 100 + i * 0.1 + np.sin(i / 24) * 10
        
        # Add some anomalies
        if i in [100, 200, 500]:
            value *= 2  # Spike anomaly
        
        values.append(value)
    
    return pd.DataFrame({
        'timestamp': timestamps,
        'value': values
    })


@pytest.fixture
def empty_metric_stream() -> pd.DataFrame:
    """Return empty DataFrame for testing edge cases."""
    return pd.DataFrame(columns=['timestamp', 'value'])


@pytest.fixture
def sample_schema() -> dict:
    """
    Generate sample database schema for NL2SQL testing.
    
    Returns:
        Dictionary containing schema definition
    """
    return {
        "tables": [
            {
                "name": "users",
                "columns": [
                    {"name": "id", "type": "integer", "nullable": False},
                    {"name": "email", "type": "varchar(255)", "nullable": False},
                    {"name": "created_at", "type": "timestamp", "nullable": False}
                ]
            },
            {
                "name": "orders",
                "columns": [
                    {"name": "id", "type": "integer", "nullable": False},
                    {"name": "user_id", "type": "integer", "nullable": False},
                    {"name": "amount", "type": "decimal(10,2)", "nullable": False},
                    {"name": "created_at", "type": "timestamp", "nullable": False}
                ],
                "relationships": [
                    {"type": "foreign_key", "from": "user_id", "to": "users.id"}
                ]
            }
        ]
    }

