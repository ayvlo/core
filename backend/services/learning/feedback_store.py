"""Feedback Store - Stores and manages feedback."""
from typing import Dict, List, Any, Optional
import logging
import json
from datetime import datetime, timedelta
from pathlib import Path

from backend.services.learning.system import Feedback, FeedbackType

logger = logging.getLogger(__name__)


class FeedbackStore:
    """Feedback storage and retrieval."""
    
    def __init__(self, storage_path: str = "./data/feedback.json"):
        """
        Initialize feedback store.
        
        Args:
            storage_path: Path for feedback storage
        """
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        
        # In-memory store (in production, use database)
        self.feedback_store: List[Feedback] = []
        
        # Load existing feedback
        self._load_feedback()
        
        logger.info(f"Initialized FeedbackStore with {len(self.feedback_store)} feedback entries")
    
    def _load_feedback(self):
        """Load feedback from storage."""
        if self.storage_path.exists():
            try:
                with open(self.storage_path, 'r') as f:
                    data = json.load(f)
                    
                    for item in data:
                        feedback = Feedback(
                            feedback_type=FeedbackType(item['feedback_type']),
                            model_id=item['model_id'],
                            prediction_id=item.get('prediction_id'),
                            user_id=item.get('user_id'),
                            is_correct=item.get('is_correct'),
                            correct_answer=item.get('correct_answer'),
                            user_rating=item.get('user_rating'),
                            comments=item.get('comments'),
                            metadata=item.get('metadata', {}),
                            timestamp=datetime.fromisoformat(item['timestamp'])
                        )
                        self.feedback_store.append(feedback)
                
                logger.info(f"Loaded {len(self.feedback_store)} feedback entries")
            except Exception as e:
                logger.warning(f"Could not load feedback: {e}")
                self.feedback_store = []
    
    def _save_feedback(self):
        """Save feedback to storage."""
        try:
            data = []
            for feedback in self.feedback_store:
                data.append({
                    'feedback_type': feedback.feedback_type.value,
                    'model_id': feedback.model_id,
                    'prediction_id': feedback.prediction_id,
                    'user_id': feedback.user_id,
                    'is_correct': feedback.is_correct,
                    'correct_answer': feedback.correct_answer,
                    'user_rating': feedback.user_rating,
                    'comments': feedback.comments,
                    'metadata': feedback.metadata or {},
                    'timestamp': feedback.timestamp.isoformat()
                })
            
            with open(self.storage_path, 'w') as f:
                json.dump(data, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Could not save feedback: {e}")
    
    def add(self, feedback: Feedback):
        """
        Add feedback to store.
        
        Args:
            feedback: Feedback entry
        """
        self.feedback_store.append(feedback)
        self._save_feedback()
        
        logger.info(
            f"Added feedback: {feedback.feedback_type.value} "
            f"for model {feedback.model_id}"
        )
    
    def get_feedback(
        self,
        model_id: Optional[str] = None,
        feedback_type: Optional[Any] = None,
        days: Optional[int] = None,
        limit: Optional[int] = None
    ) -> List[Feedback]:
        """
        Get feedback entries.
        
        Args:
            model_id: Filter by model ID
            feedback_type: Filter by feedback type
            days: Filter by days (last N days)
            limit: Maximum number of entries
            
        Returns:
            List of feedback entries
        """
        filtered = self.feedback_store.copy()
        
        # Filter by model
        if model_id:
            filtered = [f for f in filtered if f.model_id == model_id]
        
        # Filter by type
        if feedback_type:
            filtered = [f for f in filtered if f.feedback_type == feedback_type]
        
        # Filter by days
        if days:
            cutoff = datetime.utcnow() - timedelta(days=days)
            filtered = [f for f in filtered if f.timestamp >= cutoff]
        
        # Sort by timestamp (newest first)
        filtered.sort(key=lambda x: x.timestamp, reverse=True)
        
        # Apply limit
        if limit:
            filtered = filtered[:limit]
        
        return filtered
    
    def count_feedback(
        self,
        model_id: Optional[str] = None,
        feedback_type: Optional[Any] = None,
        days: Optional[int] = None
    ) -> int:
        """
        Count feedback entries.
        
        Args:
            model_id: Filter by model ID
            feedback_type: Filter by feedback type
            days: Filter by days (last N days)
            
        Returns:
            Count of feedback entries
        """
        return len(self.get_feedback(
            model_id=model_id,
            feedback_type=feedback_type,
            days=days
        ))
    
    def get_model_ids(self) -> List[str]:
        """Get list of model IDs with feedback."""
        model_ids = set(f.model_id for f in self.feedback_store)
        return list(model_ids)
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get feedback statistics."""
        stats = {
            'total_feedback': len(self.feedback_store),
            'by_model': {},
            'by_type': {},
            'by_user': {}
        }
        
        for feedback in self.feedback_store:
            # By model
            stats['by_model'][feedback.model_id] = \
                stats['by_model'].get(feedback.model_id, 0) + 1
            
            # By type
            type_key = feedback.feedback_type.value
            stats['by_type'][type_key] = \
                stats['by_type'].get(type_key, 0) + 1
            
            # By user
            if feedback.user_id:
                stats['by_user'][feedback.user_id] = \
                    stats['by_user'].get(feedback.user_id, 0) + 1
        
        return stats

