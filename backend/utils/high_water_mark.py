"""High water mark tracking for incremental loading."""
from typing import Optional, Dict, Any
import logging
import json
import os
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class HighWaterMarkManager:
    """Manager for high water marks in incremental loading."""
    
    def __init__(self, storage_path: str = "./data/high_water_marks.json"):
        """Initialize high water mark manager."""
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self._marks: Dict[str, Any] = self._load_marks()
    
    def _load_marks(self) -> Dict[str, Any]:
        """Load high water marks from storage."""
        if self.storage_path.exists():
            try:
                with open(self.storage_path, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Could not load high water marks: {e}")
        return {}
    
    def _save_marks(self):
        """Save high water marks to storage."""
        try:
            with open(self.storage_path, 'w') as f:
                json.dump(self._marks, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Could not save high water marks: {e}")
    
    def get_high_water_mark(
        self,
        source: str,
        table: str,
        default: Any = None
    ) -> Optional[Any]:
        """
        Get high water mark for a source and table.
        
        Args:
            source: Source system name
            table: Table name
            default: Default value if mark doesn't exist
            
        Returns:
            High water mark value or default
        """
        key = f"{source}.{table}"
        return self._marks.get(key, default)
    
    def update_high_water_mark(
        self,
        source: str,
        table: str,
        value: Any
    ):
        """
        Update high water mark for a source and table.
        
        Args:
            source: Source system name
            table: Table name
            value: New high water mark value
        """
        key = f"{source}.{table}"
        self._marks[key] = {
            "value": value,
            "updated_at": datetime.utcnow().isoformat()
        }
        self._save_marks()
        logger.info(f"Updated high water mark for {key}: {value}")
    
    def get_incremental_query(
        self,
        source: str,
        table: str,
        timestamp_column: str = "updated_at",
        default_timestamp: Optional[str] = None
    ) -> str:
        """
        Generate SQL query for incremental loading based on high water mark.
        
        Args:
            source: Source system name
            table: Table name
            timestamp_column: Column name for timestamp comparison
            default_timestamp: Default timestamp if no mark exists
            
        Returns:
            SQL WHERE clause for incremental loading
        """
        hwm = self.get_high_water_mark(source, table)
        
        if hwm is None:
            if default_timestamp:
                return f"WHERE {timestamp_column} >= '{default_timestamp}'"
            return ""
        
        # Handle both dict and direct value
        if isinstance(hwm, dict):
            value = hwm.get("value", hwm)
        else:
            value = hwm
        
        return f"WHERE {timestamp_column} > '{value}'"

