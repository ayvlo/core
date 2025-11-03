"""Experiment Tracker - A/B testing and experiment management."""
from typing import Dict, List, Any, Optional
import logging
from dataclasses import dataclass
from datetime import datetime
import uuid

from backend.services.learning.model_registry import ModelRegistry

logger = logging.getLogger(__name__)


@dataclass
class Experiment:
    """Experiment definition."""
    experiment_id: str
    experiment_name: str
    control_model: Any
    treatment_model: Any
    metric: str
    start_date: datetime
    status: str = "running"  # running, completed, stopped
    control_results: List[float] = None
    treatment_results: List[float] = None
    significance: Optional[bool] = None
    p_value: Optional[float] = None
    
    def __post_init__(self):
        if self.control_results is None:
            self.control_results = []
        if self.treatment_results is None:
            self.treatment_results = []


class ExperimentTracker:
    """Experiment tracker for A/B testing."""
    
    def __init__(self, model_registry: ModelRegistry):
        """
        Initialize experiment tracker.
        
        Args:
            model_registry: Model registry for model access
        """
        self.model_registry = model_registry
        self.experiments: Dict[str, Experiment] = {}
        
        logger.info("Initialized ExperimentTracker")
    
    def create_experiment(
        self,
        experiment_name: str,
        control_model: Any,
        treatment_model: Any,
        metric: str = "accuracy",
        min_samples: int = 100
    ) -> Experiment:
        """
        Create A/B test experiment.
        
        Args:
            experiment_name: Experiment name
            control_model: Control model (current model)
            treatment_model: Treatment model (new model)
            metric: Metric to compare (accuracy, precision, recall, etc.)
            min_samples: Minimum samples per group
            
        Returns:
            Experiment object
        """
        experiment_id = str(uuid.uuid4())
        
        experiment = Experiment(
            experiment_id=experiment_id,
            experiment_name=experiment_name,
            control_model=control_model,
            treatment_model=treatment_model,
            metric=metric,
            start_date=datetime.utcnow(),
            status="running"
        )
        
        self.experiments[experiment_id] = experiment
        
        logger.info(
            f"Created experiment: {experiment_name} ({experiment_id})"
        )
        
        return experiment
    
    def record_result(
        self,
        experiment_id: str,
        group: str,  # 'control' or 'treatment'
        value: float
    ):
        """
        Record experiment result.
        
        Args:
            experiment_id: Experiment ID
            group: Group name ('control' or 'treatment')
            value: Metric value
        """
        if experiment_id not in self.experiments:
            logger.warning(f"Experiment {experiment_id} not found")
            return
        
        experiment = self.experiments[experiment_id]
        
        if group == 'control':
            experiment.control_results.append(value)
        elif group == 'treatment':
            experiment.treatment_results.append(value)
        else:
            logger.warning(f"Unknown group: {group}")
            return
        
        # Check if experiment is complete
        min_samples = min(len(experiment.control_results), len(experiment.treatment_results))
        if min_samples >= 100:  # Minimum samples for significance
            self._analyze_experiment(experiment)
    
    def _analyze_experiment(self, experiment: Experiment):
        """Analyze experiment for statistical significance."""
        try:
            from scipy import stats
            
            control = experiment.control_results
            treatment = experiment.treatment_results
            
            if len(control) < 2 or len(treatment) < 2:
                return
            
            # Perform t-test
            t_stat, p_value = stats.ttest_ind(control, treatment)
            
            experiment.p_value = p_value
            experiment.significance = p_value < 0.05  # 95% confidence
            
            # Calculate means
            control_mean = sum(control) / len(control)
            treatment_mean = sum(treatment) / len(treatment)
            
            improvement = (treatment_mean - control_mean) / control_mean if control_mean > 0 else 0
            
            logger.info(
                f"Experiment {experiment.experiment_id}: "
                f"p-value={p_value:.4f}, significant={experiment.significance}, "
                f"improvement={improvement*100:.2f}%"
            )
            
            if experiment.significance and improvement > 0:
                experiment.status = "completed"
                logger.info(f"Experiment {experiment.experiment_id} shows significant improvement")
            
        except Exception as e:
            logger.error(f"Error analyzing experiment: {e}")
    
    def is_significant(self, experiment_id: str) -> bool:
        """
        Check if experiment is statistically significant.
        
        Args:
            experiment_id: Experiment ID
            
        Returns:
            True if significant, False otherwise
        """
        if experiment_id not in self.experiments:
            return False
        
        experiment = self.experiments[experiment_id]
        
        if experiment.significance is None:
            # Analyze if not yet analyzed
            self._analyze_experiment(experiment)
        
        return experiment.significance or False
    
    def get_results(self, experiment_id: str) -> Dict[str, Any]:
        """
        Get experiment results.
        
        Args:
            experiment_id: Experiment ID
            
        Returns:
            Dictionary with experiment results
        """
        if experiment_id not in self.experiments:
            return {}
        
        experiment = self.experiments[experiment_id]
        
        control_mean = sum(experiment.control_results) / len(experiment.control_results) if experiment.control_results else 0
        treatment_mean = sum(experiment.treatment_results) / len(experiment.treatment_results) if experiment.treatment_results else 0
        
        improvement = (treatment_mean - control_mean) / control_mean if control_mean > 0 else 0
        
        return {
            'experiment_id': experiment.experiment_id,
            'experiment_name': experiment.experiment_name,
            'status': experiment.status,
            'metric': experiment.metric,
            'control_mean': control_mean,
            'treatment_mean': treatment_mean,
            'improvement': improvement,
            'p_value': experiment.p_value,
            'significant': experiment.significance,
            'control_samples': len(experiment.control_results),
            'treatment_samples': len(experiment.treatment_results)
        }

