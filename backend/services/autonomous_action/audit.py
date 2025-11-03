"""Audit Trail - Compliance logging for all actions."""
from typing import Dict, List, Any, Optional
import logging
import json
from datetime import datetime
from pathlib import Path

from backend.services.autonomous_action.engine import Recommendation, ActionResult

logger = logging.getLogger(__name__)


class AuditTrail:
    """Audit trail for compliance and logging."""
    
    def __init__(self, storage_path: str = "./data/audit_trail.json"):
        """
        Initialize audit trail.
        
        Args:
            storage_path: Path for audit trail storage
        """
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        
        # In-memory history (in production, use database)
        self.history: List[Dict[str, Any]] = []
        
        # Load existing history if file exists
        self._load_history()
        
        logger.info(f"Initialized AuditTrail at {storage_path}")
    
    def _load_history(self):
        """Load audit trail history from storage."""
        if self.storage_path.exists():
            try:
                with open(self.storage_path, 'r') as f:
                    self.history = json.load(f)
                logger.info(f"Loaded {len(self.history)} audit trail records")
            except Exception as e:
                logger.warning(f"Could not load audit trail: {e}")
                self.history = []
    
    def _save_history(self):
        """Save audit trail history to storage."""
        try:
            with open(self.storage_path, 'w') as f:
                json.dump(self.history, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Could not save audit trail: {e}")
    
    def log(
        self,
        action: Recommendation,
        result: ActionResult
    ):
        """
        Log an action and its result.
        
        Args:
            action: Recommendation that was executed
            result: Result of execution
        """
        audit_record = {
            'timestamp': datetime.utcnow().isoformat(),
            'agent_type': action.agent_type,
            'priority': action.priority,
            'params': action.params,
            'success': result.success,
            'status': result.status.value if hasattr(result.status, 'value') else str(result.status),
            'message': result.message,
            'execution_time': result.execution_time,
            'transaction_id': result.transaction_id,
            'rolled_back': result.rolled_back,
            'error': result.error,
            'user_id': action.user_id,
            'anomaly_id': action.anomaly_id,
            'causal_explanation_id': action.causal_explanation_id
        }
        
        # Add to history
        self.history.append(audit_record)
        
        # Keep only last 10000 records in memory
        if len(self.history) > 10000:
            self.history = self.history[-10000:]
        
        # Save to storage
        self._save_history()
        
        # Log to logger
        log_level = logging.INFO if result.success else logging.ERROR
        logger.log(
            log_level,
            f"Audit: {action.agent_type} - "
            f"{'SUCCESS' if result.success else 'FAILED'} - "
            f"{result.message}"
        )
    
    def get_history(
        self,
        agent_type: Optional[str] = None,
        limit: int = 100,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Get audit trail history.
        
        Args:
            agent_type: Filter by agent type
            limit: Maximum number of records
            start_date: Filter by start date
            end_date: Filter by end date
            
        Returns:
            List of audit records
        """
        filtered_history = self.history.copy()
        
        # Filter by agent type
        if agent_type:
            filtered_history = [
                record for record in filtered_history
                if record.get('agent_type') == agent_type
            ]
        
        # Filter by date range
        if start_date:
            filtered_history = [
                record for record in filtered_history
                if datetime.fromisoformat(record['timestamp']) >= start_date
            ]
        
        if end_date:
            filtered_history = [
                record for record in filtered_history
                if datetime.fromisoformat(record['timestamp']) <= end_date
            ]
        
        # Sort by timestamp (newest first) and limit
        filtered_history.sort(
            key=lambda x: x['timestamp'],
            reverse=True
        )
        
        return filtered_history[:limit]
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get statistics from audit trail."""
        if not self.history:
            return {}
        
        # Count by agent type
        by_agent = {}
        by_status = {}
        total_actions = len(self.history)
        successful_actions = sum(1 for r in self.history if r.get('success', False))
        
        for record in self.history:
            agent_type = record.get('agent_type', 'unknown')
            status = record.get('status', 'unknown')
            
            by_agent[agent_type] = by_agent.get(agent_type, 0) + 1
            by_status[status] = by_status.get(status, 0) + 1
        
        return {
            'total_actions': total_actions,
            'successful_actions': successful_actions,
            'failed_actions': total_actions - successful_actions,
            'success_rate': successful_actions / total_actions if total_actions > 0 else 0,
            'by_agent_type': by_agent,
            'by_status': by_status
        }

