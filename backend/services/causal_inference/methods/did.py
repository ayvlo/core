"""Difference-in-Differences (DID) method."""
from typing import Dict, List, Any
import logging
import pandas as pd
import numpy as np
from scipy import stats

from backend.services.causal_inference.methods.base_method import BaseCausalMethod

logger = logging.getLogger(__name__)


class DID(BaseCausalMethod):
    """
    Difference-in-Differences method.
    
    Estimates causal effects by comparing:
    - Changes over time in treatment group
    - Changes over time in control group
    
    DID = (Treatment_After - Treatment_Before) - (Control_After - Control_Before)
    """
    
    def __init__(self):
        """Initialize DID method."""
        pass
    
    def estimate(
        self,
        treatment: List[str],
        outcome: str,
        confounders: List[str],
        data: pd.DataFrame
    ) -> Dict[str, Any]:
        """
        Estimate causal effect using Difference-in-Differences.
        
        Args:
            treatment: Treatment variables (binary or categorical)
            outcome: Outcome variable
            confounders: Confounders (not used in basic DID)
            data: Panel data with time and group indicators
            
        Returns:
            Dictionary with estimated effects and confidence intervals
        """
        self.validate_inputs(treatment, outcome, data)
        
        try:
            # Assume first treatment variable is the main treatment
            treatment_var = treatment[0]
            
            # Check if we have time and group indicators
            if 'time' not in data.columns and 'timestamp' not in data.columns:
                logger.warning("No time indicator found - using index as time")
                data = data.copy()
                data['time'] = range(len(data))
                time_col = 'time'
            else:
                time_col = 'time' if 'time' in data.columns else 'timestamp'
            
            # Convert time to binary (before/after)
            if data[time_col].dtype in ['object', 'datetime64[ns]']:
                # Convert to binary: 0 = before, 1 = after
                time_values = pd.to_datetime(data[time_col])
                median_time = time_values.median()
                data['time_binary'] = (time_values > median_time).astype(int)
            else:
                median_time = data[time_col].median()
                data['time_binary'] = (data[time_col] > median_time).astype(int)
            
            # Convert treatment to binary if needed
            if data[treatment_var].dtype not in ['int64', 'bool']:
                # Assume treated = 1, control = 0
                unique_values = data[treatment_var].unique()
                if len(unique_values) == 2:
                    data['treatment_binary'] = (data[treatment_var] == unique_values[1]).astype(int)
                else:
                    # Use median split
                    median_treatment = data[treatment_var].median()
                    data['treatment_binary'] = (data[treatment_var] > median_treatment).astype(int)
            else:
                data['treatment_binary'] = data[treatment_var].astype(int)
            
            # Calculate DID
            # Group by treatment and time
            grouped = data.groupby(['treatment_binary', 'time_binary'])[outcome].agg(['mean', 'std', 'count'])
            
            # Extract means
            control_before = grouped.loc[(0, 0), 'mean'] if (0, 0) in grouped.index else 0
            control_after = grouped.loc[(0, 1), 'mean'] if (0, 1) in grouped.index else 0
            treated_before = grouped.loc[(1, 0), 'mean'] if (1, 0) in grouped.index else 0
            treated_after = grouped.loc[(1, 1), 'mean'] if (1, 1) in grouped.index else 0
            
            # Calculate DID
            did_effect = (treated_after - treated_before) - (control_after - control_before)
            
            # Calculate standard error (simplified)
            # Use t-test for significance
            treated_change = treated_after - treated_before
            control_change = control_after - control_before
            
            # Standard error approximation
            control_before_n = grouped.loc[(0, 0), 'count'] if (0, 0) in grouped.index else 1
            control_after_n = grouped.loc[(0, 1), 'count'] if (0, 1) in grouped.index else 1
            treated_before_n = grouped.loc[(1, 0), 'count'] if (1, 0) in grouped.index else 1
            treated_after_n = grouped.loc[(1, 1), 'count'] if (1, 1) in grouped.index else 1
            
            control_before_std = grouped.loc[(0, 0), 'std'] if (0, 0) in grouped.index else 0
            control_after_std = grouped.loc[(0, 1), 'std'] if (0, 1) in grouped.index else 0
            treated_before_std = grouped.loc[(1, 0), 'std'] if (1, 0) in grouped.index else 0
            treated_after_std = grouped.loc[(1, 1), 'std'] if (1, 1) in grouped.index else 0
            
            # Variance of difference
            var_control = (control_before_std**2 / control_before_n) + (control_after_std**2 / control_after_n)
            var_treated = (treated_before_std**2 / treated_before_n) + (treated_after_std**2 / treated_after_n)
            
            se_did = np.sqrt(var_control + var_treated)
            
            # Confidence interval (95%)
            z_score = 1.96
            ci_lower = did_effect - z_score * se_did
            ci_upper = did_effect + z_score * se_did
            
            # Calculate p-value (two-sided)
            if se_did > 0:
                z_stat = did_effect / se_did
                p_value = 2 * (1 - stats.norm.cdf(abs(z_stat)))
            else:
                p_value = 1.0
            
            # Confidence based on p-value and effect size
            confidence = 1 - p_value if se_did > 0 else 0.5
            
            logger.info(f"DID estimated effect: {did_effect:.3f} (95% CI: [{ci_lower:.3f}, {ci_upper:.3f}])")
            
            return {
                'effects': {treatment_var: float(did_effect)},
                'confidence_intervals': {treatment_var: (float(ci_lower), float(ci_upper))},
                'confidence': float(min(0.95, max(0.1, confidence))),
                'p_value': float(p_value),
                'method': 'difference_in_differences'
            }
            
        except Exception as e:
            logger.error(f"Error in DID estimation: {e}")
            return {
                'effects': {treatment_var: 0.0},
                'confidence_intervals': {treatment_var: (0.0, 0.0)},
                'confidence': 0.1,
                'method': 'difference_in_differences'
            }

