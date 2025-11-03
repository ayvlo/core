"""Base class for autonomous action agents."""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """Base class for all autonomous action agents."""
    
    def __init__(self, dry_run: bool = False):
        """
        Initialize agent.
        
        Args:
            dry_run: Enable dry-run mode (no actual actions executed)
        """
        self.dry_run = dry_run
        self.stats = {
            'total_executions': 0,
            'successful_executions': 0,
            'failed_executions': 0
        }
    
    @abstractmethod
    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the action.
        
        Args:
            params: Parameters for execution
            
        Returns:
            Dictionary with:
                - success: bool
                - message: str
                - data: Dict with additional data
                - error: Optional[str]
        """
        pass
    
    def get_stats(self) -> Dict[str, Any]:
        """Get agent statistics."""
        return self.stats.copy()
    
    def _update_stats(self, success: bool):
        """Update agent statistics."""
        self.stats['total_executions'] += 1
        if success:
            self.stats['successful_executions'] += 1
        else:
            self.stats['failed_executions'] += 1

