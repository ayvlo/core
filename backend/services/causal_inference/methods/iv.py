"""Instrumental Variables (IV) method."""
from typing import Dict, List, Any, Optional
import logging
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from scipy import stats

from backend.services.causal_inference.methods.base_method import BaseCausalMethod

logger = logging.getLogger(__name__)


class IV(BaseCausalMethod):
    """
    Instrumental Variables method.
    
    Estimates causal effects when treatment is endogenous by using
    an instrument that affects treatment but not outcome directly.
    
    Two-stage least squares (2SLS):
    1. Regress treatment on instrument
    2. Regress outcome on predicted treatment
    """
    
    def __init__(self):
        """Initialize IV method."""
        pass
    
    def estimate(
        self,
        treatment: List[str],
        outcome: str,
        confounders: List[str],
        data: pd.DataFrame,
        instrument: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Estimate causal effect using Instrumental Variables.
        
        Args:
            treatment: Treatment variables
            outcome: Outcome variable
            confounders: Confounders (not used in basic IV)
            data: Data for estimation
            instrument: Instrumental variable (auto-detected if not provided)
            
        Returns:
            Dictionary with estimated effects and confidence intervals
        """
        self.validate_inputs(treatment, outcome, data)
        
        try:
            treatment_var = treatment[0]
            
            # Find instrument if not provided
            if instrument is None:
                instrument = self._find_instrument(data, treatment_var, outcome)
            
            if instrument is None:
                logger.warning("No suitable instrument found")
                return {
                    'effects': {treatment_var: 0.0},
                    'confidence_intervals': {treatment_var: (0.0, 0.0)},
                    'confidence': 0.1,
                    'method': 'instrumental_variables'
                }
            
            # Two-stage least squares (2SLS)
            
            # Stage 1: Regress treatment on instrument
            X1 = data[[instrument]].values
            X1 = np.column_stack([np.ones(len(data)), X1])  # Add intercept
            y1 = data[treatment_var].values
            
            model1 = LinearRegression()
            model1.fit(X1, y1)
            predicted_treatment = model1.predict(X1)
            
            # Stage 2: Regress outcome on predicted treatment
            X2 = predicted_treatment.reshape(-1, 1)
            X2 = np.column_stack([np.ones(len(data)), X2])  # Add intercept
            y2 = data[outcome].values
            
            model2 = LinearRegression()
            model2.fit(X2, y2)
            
            # Get coefficient (causal effect)
            iv_effect = model2.coef_[0]
            
            # Calculate standard error
            residuals = y2 - model2.predict(X2)
            mse = np.mean(residuals**2)
            
            # Variance of IV estimator
            var_iv = mse / np.sum((predicted_treatment - np.mean(predicted_treatment))**2)
            se_iv = np.sqrt(var_iv)
            
            # Confidence interval (95%)
            z_score = 1.96
            ci_lower = iv_effect - z_score * se_iv
            ci_upper = iv_effect + z_score * se_iv
            
            # P-value
            if se_iv > 0:
                t_stat = iv_effect / se_iv
                p_value = 2 * (1 - stats.norm.cdf(abs(t_stat)))
                confidence = 1 - p_value
            else:
                p_value = 1.0
                confidence = 0.5
            
            # Check instrument strength (first stage F-statistic)
            # Strong instrument: F > 10
            ssr1 = np.sum((y1 - model1.predict(X1))**2)
            sse1 = np.sum((model1.predict(X1) - np.mean(y1))**2)
            f_stat = (sse1 / 1) / (ssr1 / (len(data) - 2)) if ssr1 > 0 else 0
            
            instrument_strength = 'strong' if f_stat > 10 else 'weak'
            
            logger.info(
                f"IV estimated effect: {iv_effect:.3f} "
                f"(95% CI: [{ci_lower:.3f}, {ci_upper:.3f}], "
                f"instrument: {instrument}, F-stat: {f_stat:.2f})"
            )
            
            return {
                'effects': {treatment_var: float(iv_effect)},
                'confidence_intervals': {treatment_var: (float(ci_lower), float(ci_upper))},
                'confidence': float(min(0.95, max(0.1, confidence))),
                'p_value': float(p_value),
                'instrument': instrument,
                'f_statistic': float(f_stat),
                'instrument_strength': instrument_strength,
                'method': 'instrumental_variables'
            }
            
        except Exception as e:
            logger.error(f"Error in IV estimation: {e}")
            return {
                'effects': {treatment_var: 0.0},
                'confidence_intervals': {treatment_var: (0.0, 0.0)},
                'confidence': 0.1,
                'method': 'instrumental_variables'
            }
    
    def _find_instrument(
        self,
        data: pd.DataFrame,
        treatment: str,
        outcome: str
    ) -> Optional[str]:
        """
        Find a suitable instrument.
        
        Instrument criteria:
        - Correlated with treatment
        - Not directly correlated with outcome (after controlling for treatment)
        """
        # Find variables correlated with treatment but less with outcome
        potential_instruments = [
            col for col in data.columns
            if col not in [treatment, outcome]
            and data[col].dtype in ['int64', 'float64']
        ]
        
        best_instrument = None
        best_score = 0.0
        
        for var in potential_instruments:
            # Correlation with treatment
            corr_treatment = abs(data[[treatment, var]].corr().iloc[0, 1])
            
            # Correlation with outcome (should be lower)
            corr_outcome = abs(data[[outcome, var]].corr().iloc[0, 1])
            
            # Score: high correlation with treatment, low with outcome
            score = corr_treatment - corr_outcome
            
            if score > best_score and corr_treatment > 0.1:  # Minimum correlation
                best_score = score
                best_instrument = var
        
        return best_instrument

