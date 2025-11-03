"""Learning System - Gets smarter over time through feedback."""
from typing import Dict, List, Any, Optional
import logging
from datetime import datetime
from dataclasses import dataclass
from enum import Enum

from backend.services.learning.feedback_store import FeedbackStore
from backend.services.learning.model_registry import ModelRegistry
from backend.services.learning.experiment_tracker import ExperimentTracker
from backend.services.learning.retrainer import ModelRetrainer
from backend.services.learning.rollout import GradualRollout

logger = logging.getLogger(__name__)


class FeedbackType(Enum):
    """Types of feedback."""
    ANOMALY_CORRECTION = "anomaly_correction"
    CAUSAL_EXPLANATION = "causal_explanation"
    ACTION_RESULT = "action_result"
    NL2SQL_CORRECTION = "nl2sql_correction"
    USER_RATING = "user_rating"


@dataclass
class Feedback:
    """Feedback entry."""
    feedback_type: FeedbackType
    model_id: str
    prediction_id: Optional[str] = None
    user_id: Optional[str] = None
    is_correct: Optional[bool] = None
    correct_answer: Optional[Any] = None
    user_rating: Optional[int] = None  # 1-5 scale
    comments: Optional[str] = None
    metadata: Dict[str, Any] = None
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()
        if self.metadata is None:
            self.metadata = {}


class LearningSystem:
    """
    Learning System - Gets smarter over time.
    
    Features:
    - Feedback collection and storage
    - Model retraining based on feedback
    - A/B testing with experiment tracking
    - Gradual rollout of improved models
    - MLflow integration for model registry
    """
    
    def __init__(
        self,
        feedback_threshold: int = 100,
        enable_mlflow: bool = True,
        mlflow_tracking_uri: Optional[str] = None
    ):
        """
        Initialize learning system.
        
        Args:
            feedback_threshold: Minimum feedback count before retraining
            enable_mlflow: Enable MLflow tracking
            mlflow_tracking_uri: MLflow tracking URI (defaults to local)
        """
        # Feedback store
        self.feedback_store = FeedbackStore()
        
        # Model registry (MLflow)
        self.model_registry = ModelRegistry(
            enable_mlflow=enable_mlflow,
            tracking_uri=mlflow_tracking_uri
        )
        
        # Experiment tracker
        self.experiment_tracker = ExperimentTracker(
            model_registry=self.model_registry
        )
        
        # Model retrainer
        self.retrainer = ModelRetrainer(
            model_registry=self.model_registry
        )
        
        # Gradual rollout
        self.rollout = GradualRollout(
            model_registry=self.model_registry
        )
        
        # Configuration
        self.feedback_threshold = feedback_threshold
        self.current_models: Dict[str, Any] = {}  # Model name -> model version
        
        logger.info(
            f"Initialized LearningSystem with "
            f"feedback threshold: {feedback_threshold}"
        )
    
    def incorporate_feedback(self, feedback: Feedback):
        """
        Incorporate feedback into the learning system.
        
        Args:
            feedback: Feedback entry
        """
        logger.info(
            f"Incorporating feedback: type={feedback.feedback_type.value}, "
            f"model={feedback.model_id}, correct={feedback.is_correct}"
        )
        
        # Store feedback
        self.feedback_store.add(feedback)
        
        # Check if should retrain
        if self.should_retrain(feedback.model_id):
            logger.info(f"Enough feedback accumulated for {feedback.model_id} - triggering retrain")
            self._trigger_retrain(feedback.model_id)
    
    def should_retrain(self, model_id: Optional[str] = None) -> bool:
        """
        Check if enough feedback accumulated to trigger retraining.
        
        Args:
            model_id: Specific model to check (checks all if None)
            
        Returns:
            True if should retrain, False otherwise
        """
        if model_id:
            feedback_count = self.feedback_store.count_feedback(
                model_id=model_id
            )
            return feedback_count >= self.feedback_threshold
        else:
            # Check all models
            for model_id in self.feedback_store.get_model_ids():
                feedback_count = self.feedback_store.count_feedback(
                    model_id=model_id
                )
                if feedback_count >= self.feedback_threshold:
                    return True
            return False
    
    def _trigger_retrain(self, model_id: str):
        """
        Trigger model retraining.
        
        Args:
            model_id: Model ID to retrain
        """
        try:
            logger.info(f"Starting retraining for model: {model_id}")
            
            # Get feedback for this model
            feedback = self.feedback_store.get_feedback(
                model_id=model_id,
                limit=10000  # Get all feedback
            )
            
            if not feedback:
                logger.warning(f"No feedback found for model {model_id}")
                return
            
            # Get current model
            current_model = self.current_models.get(model_id)
            if not current_model:
                logger.warning(f"No current model found for {model_id}")
                return
            
            # Retrain model with feedback
            new_model = self.retrainer.retrain(
                model_id=model_id,
                current_model=current_model,
                feedback=feedback
            )
            
            if not new_model:
                logger.error(f"Retraining failed for model {model_id}")
                return
            
            # Register new model in MLflow
            new_model_version = self.model_registry.register_model(
                model_name=model_id,
                model=new_model,
                metrics={
                    'feedback_count': len(feedback),
                    'training_timestamp': datetime.utcnow().isoformat()
                }
            )
            
            logger.info(
                f"New model version registered: {model_id} v{new_model_version}"
            )
            
            # Create A/B test experiment
            experiment = self.experiment_tracker.create_experiment(
                experiment_name=f"{model_id}_ab_test_{new_model_version}",
                control_model=self.current_models[model_id],
                treatment_model=new_model_version,
                metric='accuracy'  # or 'anomaly_detection_accuracy', etc.
            )
            
            logger.info(f"Created A/B test experiment: {experiment.experiment_id}")
            
            # Check if experiment is significant (would check after running)
            # For now, simulate gradual rollout
            self.gradual_rollout(new_model_version, model_id=model_id)
        
        except Exception as e:
            logger.error(f"Error during retraining: {e}", exc_info=True)
    
    def gradual_rollout(
        self,
        new_model_version: str,
        model_id: str,
        initial_percentage: float = 0.1
    ):
        """
        Gradually rollout new model.
        
        Args:
            new_model_version: New model version
            model_id: Model ID
            initial_percentage: Initial rollout percentage (default 10%)
        """
        logger.info(
            f"Starting gradual rollout for {model_id} v{new_model_version}: "
            f"{initial_percentage*100:.0f}%"
        )
        
        rollout_config = self.rollout.start_rollout(
            model_name=model_id,
            new_version=new_model_version,
            initial_percentage=initial_percentage
        )
        
        logger.info(f"Rollout started: {rollout_config.rollout_id}")
    
    def get_model_performance(
        self,
        model_id: str,
        days: int = 30
    ) -> Dict[str, Any]:
        """
        Get model performance metrics.
        
        Args:
            model_id: Model ID
            days: Number of days to analyze
            
        Returns:
            Dictionary with performance metrics
        """
        feedback = self.feedback_store.get_feedback(
            model_id=model_id,
            days=days
        )
        
        if not feedback:
            return {
                'total_feedback': 0,
                'accuracy': 0.0,
                'average_rating': 0.0
            }
        
        correct_count = sum(1 for f in feedback if f.is_correct is True)
        incorrect_count = sum(1 for f in feedback if f.is_correct is False)
        total_labeled = correct_count + incorrect_count
        
        accuracy = correct_count / total_labeled if total_labeled > 0 else 0.0
        
        ratings = [f.user_rating for f in feedback if f.user_rating]
        avg_rating = sum(ratings) / len(ratings) if ratings else 0.0
        
        return {
            'total_feedback': len(feedback),
            'accuracy': accuracy,
            'correct_predictions': correct_count,
            'incorrect_predictions': incorrect_count,
            'average_rating': avg_rating,
            'days_analyzed': days
        }
    
    def get_experiment_results(
        self,
        experiment_id: str
    ) -> Dict[str, Any]:
        """
        Get A/B test experiment results.
        
        Args:
            experiment_id: Experiment ID
            
        Returns:
            Dictionary with experiment results
        """
        return self.experiment_tracker.get_results(experiment_id)

