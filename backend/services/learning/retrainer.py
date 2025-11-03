"""Model Retrainer - Retrains models with feedback."""
from typing import Dict, List, Any, Optional
import logging
import pandas as pd
import numpy as np

from backend.services.learning.model_registry import ModelRegistry
from backend.services.learning.system import Feedback

logger = logging.getLogger(__name__)


class ModelRetrainer:
    """Model retrainer using feedback."""
    
    def __init__(self, model_registry: ModelRegistry):
        """
        Initialize model retrainer.
        
        Args:
            model_registry: Model registry for accessing models
        """
        self.model_registry = model_registry
        logger.info("Initialized ModelRetrainer")
    
    def retrain(
        self,
        model_id: str,
        current_model: Any,
        feedback: List[Feedback]
    ) -> Optional[Any]:
        """
        Retrain model with feedback.
        
        Args:
            model_id: Model ID
            current_model: Current model to retrain
            feedback: Feedback entries for retraining
            
        Returns:
            Retrained model or None if retraining fails
        """
        try:
            logger.info(f"Retraining model {model_id} with {len(feedback)} feedback entries")
            
            # Prepare training data from feedback
            training_data = self._prepare_training_data(feedback)
            
            if not training_data:
                logger.warning("No training data prepared from feedback")
                return None
            
            # Retrain based on model type
            if hasattr(current_model, 'fit'):
                # scikit-learn style model
                new_model = self._retrain_sklearn_model(current_model, training_data)
            elif hasattr(current_model, 'train'):
                # TensorFlow/PyTorch style model
                new_model = self._retrain_neural_model(current_model, training_data)
            else:
                logger.warning(f"Unknown model type for {model_id}")
                return None
            
            logger.info(f"Model {model_id} retrained successfully")
            
            return new_model
        
        except Exception as e:
            logger.error(f"Error retraining model {model_id}: {e}", exc_info=True)
            return None
    
    def _prepare_training_data(self, feedback: List[Feedback]) -> Optional[Dict[str, Any]]:
        """
        Prepare training data from feedback.
        
        Args:
            feedback: Feedback entries
            
        Returns:
            Dictionary with training data (X, y) or None
        """
        # Filter feedback with correct answers
        labeled_feedback = [
            f for f in feedback
            if f.is_correct is not None and f.correct_answer is not None
        ]
        
        if not labeled_feedback:
            return None
        
        # Extract features and labels
        X = []
        y = []
        
        for feedback_entry in labeled_feedback:
            # Extract features from metadata
            features = feedback_entry.metadata.get('features', {})
            if features:
                X.append(features)
                
                # Use correct answer as label
                y.append(feedback_entry.correct_answer)
        
        if not X or not y:
            return None
        
        return {
            'X': np.array(X),
            'y': np.array(y)
        }
    
    def _retrain_sklearn_model(
        self,
        current_model: Any,
        training_data: Dict[str, Any]
    ) -> Any:
        """
        Retrain scikit-learn style model.
        
        Args:
            current_model: Current model
            training_data: Training data dictionary
            
        Returns:
            Retrained model
        """
        # Clone model to avoid modifying original
        from sklearn.base import clone
        new_model = clone(current_model)
        
        # Retrain with new data
        X = training_data['X']
        y = training_data['y']
        
        new_model.fit(X, y)
        
        return new_model
    
    def _retrain_neural_model(
        self,
        current_model: Any,
        training_data: Dict[str, Any]
    ) -> Any:
        """
        Retrain neural network model.
        
        Args:
            current_model: Current model
            training_data: Training data dictionary
            
        Returns:
            Retrained model
        """
        # For TensorFlow/Keras models
        if hasattr(current_model, 'fit'):
            X = training_data['X']
            y = training_data['y']
            
            # Fine-tune with new data
            current_model.fit(
                X, y,
                epochs=5,
                batch_size=32,
                verbose=0
            )
            
            return current_model
        else:
            logger.warning("Unknown neural network model type")
            return current_model

