"""Base class for causal inference methods."""
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Tuple
import pandas as pd


class BaseCausalMethod(ABC):
    """Base class for all causal inference methods."""
    
    @abstractmethod
    def estimate(
        self,
        treatment: List[str],
        outcome: str,
        confounders: List[str],
        data: pd.DataFrame
    ) -> Dict[str, Any]:
        """
        Estimate causal effects.
        
        Args:
            treatment: Treatment variables
            outcome: Outcome variable
            confounders: Confounders to adjust for
            data: Data for estimation
            
        Returns:
            Dictionary with:
                - effects: Dict of variable -> effect size
                - confidence_intervals: Dict of variable -> (lower, upper)
                - confidence: Overall confidence score (0-1)
        """
        pass
    
    def validate_inputs(
        self,
        treatment: List[str],
        outcome: str,
        data: pd.DataFrame
    ) -> bool:
        """Validate inputs for estimation."""
        if not treatment:
            raise ValueError("Treatment variables must be specified")
        
        if not outcome:
            raise ValueError("Outcome variable must be specified")
        
        # Check if variables exist in data
        for var in treatment + [outcome]:
            if var not in data.columns:
                raise ValueError(f"Variable {var} not found in data")
        
        return True

