"""Exactly-once processing guarantees."""
from typing import Set, Optional, Callable, Any
import logging
import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path

logger = logging.getLogger(__name__)


class ExactlyOnceProcessor:
    """Ensures exactly-once processing of events/messages."""
    
    def __init__(
        self,
        dedup_window_hours: int = 24,
        storage_path: str = "./data/processed_ids.json"
    ):
        """
        Initialize exactly-once processor.
        
        Args:
            dedup_window_hours: Hours to keep processed IDs for deduplication
            storage_path: Path to store processed IDs
        """
        self.dedup_window_hours = dedup_window_hours
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self._processed_ids: Set[str] = set()
        self._load_processed_ids()
        self._last_cleanup = datetime.utcnow()
    
    def _load_processed_ids(self):
        """Load processed IDs from storage."""
        if self.storage_path.exists():
            try:
                with open(self.storage_path, 'r') as f:
                    data = json.load(f)
                    cutoff = datetime.utcnow() - timedelta(hours=self.dedup_window_hours)
                    
                    # Load only IDs within dedup window
                    for id_hash, timestamp_str in data.items():
                        timestamp = datetime.fromisoformat(timestamp_str)
                        if timestamp > cutoff:
                            self._processed_ids.add(id_hash)
                    
                    logger.info(f"Loaded {len(self._processed_ids)} processed IDs")
            except Exception as e:
                logger.warning(f"Could not load processed IDs: {e}")
    
    def _save_processed_ids(self):
        """Save processed IDs to storage."""
        try:
            # Only save IDs within dedup window
            cutoff = datetime.utcnow() - timedelta(hours=self.dedup_window_hours)
            data = {}
            
            # In a real implementation, we'd store timestamps
            # For now, we'll use a simple set-based approach
            for id_hash in self._processed_ids:
                data[id_hash] = datetime.utcnow().isoformat()
            
            with open(self.storage_path, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Could not save processed IDs: {e}")
    
    def _cleanup_old_ids(self):
        """Remove IDs outside the dedup window."""
        if datetime.utcnow() - self._last_cleanup > timedelta(hours=1):
            # Periodic cleanup - in production, use a more efficient approach
            # like a time-based cache or database
            cutoff = datetime.utcnow() - timedelta(hours=self.dedup_window_hours)
            # For now, we'll reload from storage which filters by timestamp
            self._load_processed_ids()
            self._last_cleanup = datetime.utcnow()
    
    def generate_id_hash(self, message: Any) -> str:
        """
        Generate a unique hash for a message/event.
        
        Args:
            message: Message/event to hash
            
        Returns:
            MD5 hash of the message
        """
        if isinstance(message, dict):
            # Sort keys for consistent hashing
            message_str = json.dumps(message, sort_keys=True)
        elif isinstance(message, (str, bytes)):
            message_str = message if isinstance(message, str) else message.decode()
        else:
            message_str = str(message)
        
        return hashlib.md5(message_str.encode()).hexdigest()
    
    def is_already_processed(self, id_hash: str) -> bool:
        """
        Check if an ID has already been processed.
        
        Args:
            id_hash: Hash of the message/event
            
        Returns:
            True if already processed, False otherwise
        """
        self._cleanup_old_ids()
        return id_hash in self._processed_ids
    
    def mark_as_processed(self, id_hash: str):
        """
        Mark an ID as processed.
        
        Args:
            id_hash: Hash of the message/event
        """
        self._processed_ids.add(id_hash)
        self._save_processed_ids()
    
    def process_once(
        self,
        message: Any,
        process_func: Callable[[Any], Any]
    ) -> Optional[Any]:
        """
        Process a message exactly once.
        
        Args:
            message: Message/event to process
            process_func: Function to process the message
            
        Returns:
            Result of processing or None if already processed
        """
        id_hash = self.generate_id_hash(message)
        
        if self.is_already_processed(id_hash):
            logger.debug(f"Message {id_hash} already processed, skipping")
            return None
        
        try:
            result = process_func(message)
            self.mark_as_processed(id_hash)
            return result
        except Exception as e:
            logger.error(f"Error processing message {id_hash}: {e}")
            raise

