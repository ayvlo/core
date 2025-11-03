"""Granger Causality test for time series."""
from typing import Dict, List, Any, Optional
import logging
import pandas as pd
import numpy as np
from statsmodels.tsa.stattools import grangercausalitytests
from statsmodels.tsa.vector_ar.var_model import VAR

from backend.services.causal_inference.methods.base_method import BaseCausalMethod

logger = logging.getLogger(__name__)


class GrangerTest(BaseCausalMethod):
    """
    Granger Causality test for time series data.
    
    Tests whether past values of X help predict Y beyond what
    past values of Y alone can predict.
    
    X Granger-causes Y if past X improves prediction of Y.
    """
    
    def __init__(self, maxlag: int = 4, test_stat: str = 'ssr_ftest'):
        """
        Initialize Granger Causality test.
        
        Args:
            maxlag: Maximum number of lags to test
            test_stat: Test statistic ('ssr_ftest', 'ssr_chi2test', etc.)
        """
        self.maxlag = maxlag
        self.test_stat = test_stat
    
    def estimate(
        self,
        treatment: List[str],
        outcome: str,
        confounders: List[str],
        data: pd.DataFrame
    ) -> Dict[str, Any]:
        """
        Test for Granger causality.
        
        Args:
            treatment: Treatment variables (potential causes)
            outcome: Outcome variable
            confounders: Confounders (can be included in VAR model)
            data: Time series data
            
        Returns:
            Dictionary with causality test results
        """
        self.validate_inputs(treatment, outcome, data)
        
        try:
            treatment_var = treatment[0]
            
            # Prepare data for VAR model
            # Need at least treatment and outcome
            var_data = data[[treatment_var, outcome]].copy()
            
            # Add confounders if provided
            for confounder in confounders[:3]:  # Limit to 3 to avoid overfitting
                if confounder in data.columns:
                    var_data[confounder] = data[confounder]
            
            # Remove NaN values
            var_data = var_data.dropna()
            
            if len(var_data) < self.maxlag + 10:
                logger.warning("Insufficient data for Granger test")
                return {
                    'effects': {treatment_var: 0.0},
                    'confidence_intervals': {treatment_var: (0.0, 0.0)},
                    'confidence': 0.1,
                    'method': 'granger_causality'
                }
            
            # Test Granger causality: treatment -> outcome
            test_result = grangercausalitytests(
                var_data[[outcome, treatment_var]],
                maxlag=self.maxlag,
                verbose=False
            )
            
            # Extract best lag and p-value
            best_lag = 1
            best_p_value = 1.0
            best_f_stat = 0.0
            
            for lag in range(1, min(self.maxlag + 1, len(test_result) + 1)):
                if lag in test_result:
                    lag_result = test_result[lag]
                    test_stat_result = lag_result[0].get(self.test_stat, None)
                    
                    if test_stat_result:
                        p_value = test_stat_result[1]
                        f_stat = test_stat_result[0].get('params_ftest', (0,))[0] if hasattr(test_stat_result[0], 'get') else test_stat_result[0]
                        
                        if p_value < best_p_value:
                            best_p_value = p_value
                            best_lag = lag
                            best_f_stat = f_stat if isinstance(f_stat, (int, float)) else 0.0
            
            # Granger causality exists if p-value < 0.05
            is_causal = best_p_value < 0.05
            
            # Effect size (simplified - use correlation at best lag)
            if is_causal:
                # Lag treatment variable
                lagged_treatment = var_data[treatment_var].shift(best_lag)
                outcome_aligned = var_data[outcome]
                
                # Align data
                aligned_data = pd.DataFrame({
                    'treatment': lagged_treatment,
                    'outcome': outcome_aligned
                }).dropna()
                
                if len(aligned_data) > 1:
                    correlation = aligned_data['treatment'].corr(aligned_data['outcome'])
                    effect_size = correlation if not np.isnan(correlation) else 0.0
                else:
                    effect_size = 0.0
            else:
                effect_size = 0.0
            
            # Confidence based on p-value
            confidence = 1 - best_p_value if is_causal else 0.1
            
            # Approximate confidence interval (using effect size ± standard error)
            se_effect = abs(effect_size) * np.sqrt(best_p_value) if best_p_value > 0 else abs(effect_size) * 0.1
            z_score = 1.96
            ci_lower = effect_size - z_score * se_effect
            ci_upper = effect_size + z_score * se_effect
            
            logger.info(
                f"Granger causality test: {treatment_var} -> {outcome}: "
                f"p-value={best_p_value:.4f}, lag={best_lag}, "
                f"causal={is_causal}, effect={effect_size:.3f}"
            )
            
            return {
                'effects': {treatment_var: float(effect_size)},
                'confidence_intervals': {treatment_var: (float(ci_lower), float(ci_upper))},
                'confidence': float(min(0.95, max(0.1, confidence))),
                'p_value': float(best_p_value),
                'lag': int(best_lag),
                'is_causal': bool(is_causal),
                'f_statistic': float(best_f_stat),
                'method': 'granger_causality'
            }
            
        except Exception as e:
            logger.error(f"Error in Granger causality test: {e}")
            return {
                'effects': {treatment_var: 0.0},
                'confidence_intervals': {treatment_var: (0.0, 0.0)},
                'confidence': 0.1,
                'method': 'granger_causality'
            }
    
    def discover_graph(
        self,
        data: pd.DataFrame,
        max_lag: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Discover causal graph using Granger causality.
        
        Args:
            data: Time series data
            max_lag: Maximum lag for testing (defaults to self.maxlag)
            
        Returns:
            Dictionary with discovered edges
        """
        max_lag = max_lag or self.maxlag
        
        edges = []
        nodes = list(data.columns)
        
        # Test all pairs
        for i, var1 in enumerate(nodes):
            for var2 in nodes[i+1:]:
                # Test both directions
                for treatment, outcome in [(var1, var2), (var2, var1)]:
                    try:
                        result = self.estimate(
                            treatment=[treatment],
                            outcome=outcome,
                            confounders=[],
                            data=data
                        )
                        
                        if result.get('is_causal', False):
                            edges.append({
                                'source': treatment,
                                'target': outcome,
                                'lag': result.get('lag', 1),
                                'p_value': result.get('p_value', 1.0),
                                'method': 'granger'
                            })
                    except Exception as e:
                        logger.debug(f"Error testing {treatment} -> {outcome}: {e}")
                        continue
        
        return {
            'nodes': [{'name': node} for node in nodes],
            'edges': edges,
            'method': 'granger_causality'
        }

