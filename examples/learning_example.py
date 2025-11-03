"""Example usage of learning and feedback loop."""
import logging
from datetime import datetime

from learning.system import LearningSystem, Feedback, FeedbackType

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def example_feedback_collection():
    """Example: Collecting feedback."""
    logger.info("=" * 60)
    logger.info("Example 1: Feedback Collection")
    logger.info("=" * 60)
    
    # Initialize learning system
    system = LearningSystem(feedback_threshold=5)  # Low threshold for demo
    
    # Collect feedback for anomaly detection
    feedback = Feedback(
        feedback_type=FeedbackType.ANOMALY_CORRECTION,
        model_id="anomaly_detector",
        prediction_id="pred_123",
        user_id="user_1",
        is_correct=False,
        correct_answer=True,  # Actual anomaly
        comments="This was actually an anomaly - false negative",
        metadata={
            'features': [1.0, 2.0, 3.0],
            'predicted': False,
            'actual': True
        }
    )
    
    # Incorporate feedback
    system.incorporate_feedback(feedback)
    
    logger.info("Feedback incorporated")


def example_retraining():
    """Example: Model retraining."""
    logger.info("=" * 60)
    logger.info("Example 2: Model Retraining")
    logger.info("=" * 60)
    
    system = LearningSystem(feedback_threshold=3)  # Low threshold for demo
    
    # Collect multiple feedback entries
    for i in range(5):
        feedback = Feedback(
            feedback_type=FeedbackType.ANOMALY_CORRECTION,
            model_id="anomaly_detector",
            prediction_id=f"pred_{i}",
            is_correct=i % 2 == 0,  # Alternating correct/incorrect
            correct_answer=True,
            metadata={
                'features': [float(i), float(i+1), float(i+2)]
            }
        )
        system.incorporate_feedback(feedback)
    
    logger.info(f"Feedback count: {system.feedback_store.count_feedback('anomaly_detector')}")
    logger.info(f"Should retrain: {system.should_retrain('anomaly_detector')}")


def example_ab_testing():
    """Example: A/B testing."""
    logger.info("=" * 60)
    logger.info("Example 3: A/B Testing")
    logger.info("=" * 60)
    
    system = LearningSystem()
    
    # Create experiment
    experiment = system.experiment_tracker.create_experiment(
        experiment_name="anomaly_detector_v2_ab_test",
        control_model="model_v1",
        treatment_model="model_v2",
        metric="accuracy"
    )
    
    logger.info(f"Created experiment: {experiment.experiment_id}")
    
    # Record some results (simulated)
    for i in range(100):
        system.experiment_tracker.record_result(
            experiment.experiment_id,
            group="control",
            value=0.85 + (i % 10) * 0.01  # Simulated results
        )
        
        system.experiment_tracker.record_result(
            experiment.experiment_id,
            group="treatment",
            value=0.88 + (i % 10) * 0.01  # Slightly better
        )
    
    # Check if significant
    is_significant = system.experiment_tracker.is_significant(experiment.experiment_id)
    logger.info(f"Experiment significant: {is_significant}")
    
    # Get results
    results = system.experiment_tracker.get_results(experiment.experiment_id)
    logger.info(f"Results: {results}")


def example_gradual_rollout():
    """Example: Gradual rollout."""
    logger.info("=" * 60)
    logger.info("Example 4: Gradual Rollout")
    logger.info("=" * 60)
    
    system = LearningSystem()
    
    # Start gradual rollout
    rollout = system.gradual_rollout(
        new_model_version="v2.0",
        model_id="anomaly_detector",
        initial_percentage=0.1  # Start at 10%
    )
    
    logger.info(f"Rollout started: {rollout.rollout_id}")
    logger.info(f"Initial percentage: {rollout.current_percentage*100:.0f}%")
    
    # Get current rollout percentage
    percentage = system.rollout.get_rollout_percentage("anomaly_detector")
    logger.info(f"Current rollout percentage: {percentage*100:.0f}%")


def example_performance_tracking():
    """Example: Performance tracking."""
    logger.info("=" * 60)
    logger.info("Example 5: Performance Tracking")
    logger.info("=" * 60)
    
    system = LearningSystem()
    
    # Collect some feedback
    for i in range(20):
        feedback = Feedback(
            feedback_type=FeedbackType.ANOMALY_CORRECTION,
            model_id="anomaly_detector",
            prediction_id=f"pred_{i}",
            is_correct=i % 3 != 0,  # 67% accuracy
            user_rating=4 if i % 3 != 0 else 2
        )
        system.incorporate_feedback(feedback)
    
    # Get performance metrics
    performance = system.get_model_performance("anomaly_detector", days=30)
    
    logger.info(f"Performance metrics:")
    logger.info(f"  Total feedback: {performance['total_feedback']}")
    logger.info(f"  Accuracy: {performance['accuracy']:.2%}")
    logger.info(f"  Average rating: {performance['average_rating']:.2f}")


if __name__ == "__main__":
    example_feedback_collection()
    print("\n")
    
    example_retraining()
    print("\n")
    
    example_ab_testing()
    print("\n")
    
    example_gradual_rollout()
    print("\n")
    
    example_performance_tracking()

