"""Gradual Rollout - Gradually deploys new models."""
from typing import Dict, List, Any, Optional
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
import uuid

from backend.services.learning.model_registry import ModelRegistry

logger = logging.getLogger(__name__)


@dataclass
class RolloutConfig:
    """Rollout configuration."""
    rollout_id: str
    model_name: str
    new_version: str
    current_percentage: float
    target_percentage: float = 1.0
    increment_percentage: float = 0.1  # 10% per step
    increment_interval_hours: int = 24  # 24 hours between increments
    start_date: datetime = None
    status: str = "active"  # active, completed, paused
    
    def __post_init__(self):
        if self.start_date is None:
            self.start_date = datetime.utcnow()


class GradualRollout:
    """Gradual rollout manager."""
    
    def __init__(self, model_registry: ModelRegistry):
        """
        Initialize gradual rollout.
        
        Args:
            model_registry: Model registry for model access
        """
        self.model_registry = model_registry
        self.active_rollouts: Dict[str, RolloutConfig] = {}
        
        logger.info("Initialized GradualRollout")
    
    def start_rollout(
        self,
        model_name: str,
        new_version: str,
        initial_percentage: float = 0.1,
        target_percentage: float = 1.0,
        increment_percentage: float = 0.1,
        increment_interval_hours: int = 24
    ) -> RolloutConfig:
        """
        Start gradual rollout.
        
        Args:
            model_name: Model name
            new_version: New model version
            initial_percentage: Initial rollout percentage (0.0 to 1.0)
            target_percentage: Target rollout percentage (default 1.0 = 100%)
            increment_percentage: Increment per step (default 0.1 = 10%)
            increment_interval_hours: Hours between increments
            
        Returns:
            RolloutConfig
        """
        rollout_id = str(uuid.uuid4())
        
        config = RolloutConfig(
            rollout_id=rollout_id,
            model_name=model_name,
            new_version=new_version,
            current_percentage=initial_percentage,
            target_percentage=target_percentage,
            increment_percentage=increment_percentage,
            increment_interval_hours=increment_interval_hours
        )
        
        self.active_rollouts[rollout_id] = config
        
        logger.info(
            f"Started gradual rollout for {model_name} v{new_version}: "
            f"{initial_percentage*100:.0f}%"
        )
        
        return config
    
    def get_rollout_percentage(self, model_name: str) -> float:
        """
        Get current rollout percentage for a model.
        
        Args:
            model_name: Model name
            
        Returns:
            Current rollout percentage (0.0 to 1.0)
        """
        # Find active rollout for model
        for rollout in self.active_rollouts.values():
            if rollout.model_name == model_name and rollout.status == "active":
                # Check if should increment
                self._check_increment(rollout)
                return rollout.current_percentage
        
        return 0.0  # No active rollout
    
    def _check_increment(self, rollout: RolloutConfig):
        """
        Check if rollout should be incremented.
        
        Args:
            rollout: Rollout configuration
        """
        if rollout.status != "active":
            return
        
        # Check if enough time has passed
        time_since_start = datetime.utcnow() - rollout.start_date
        hours_passed = time_since_start.total_seconds() / 3600
        
        # Calculate how many increments should have occurred
        increments = int(hours_passed / rollout.increment_interval_hours)
        
        # Calculate new percentage
        new_percentage = min(
            rollout.target_percentage,
            rollout.current_percentage + (increments * rollout.increment_percentage)
        )
        
        if new_percentage > rollout.current_percentage:
            old_percentage = rollout.current_percentage
            rollout.current_percentage = new_percentage
            
            logger.info(
                f"Rollout {rollout.rollout_id} incremented: "
                f"{old_percentage*100:.0f}% -> {new_percentage*100:.0f}%"
            )
            
            # Check if reached target
            if rollout.current_percentage >= rollout.target_percentage:
                rollout.status = "completed"
                logger.info(f"Rollout {rollout.rollout_id} completed (100%)")
    
    def pause_rollout(self, rollout_id: str):
        """Pause a rollout."""
        if rollout_id in self.active_rollouts:
            self.active_rollouts[rollout_id].status = "paused"
            logger.info(f"Rollout {rollout_id} paused")
    
    def resume_rollout(self, rollout_id: str):
        """Resume a paused rollout."""
        if rollout_id in self.active_rollouts:
            self.active_rollouts[rollout_id].status = "active"
            logger.info(f"Rollout {rollout_id} resumed")
    
    def get_active_rollouts(self) -> List[RolloutConfig]:
        """Get all active rollouts."""
        return [
            rollout for rollout in self.active_rollouts.values()
            if rollout.status == "active"
        ]

