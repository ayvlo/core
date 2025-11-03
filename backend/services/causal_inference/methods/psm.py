"""Propensity Score Matching (PSM) method."""
from typing import Dict, List, Any
import logging
import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from scipy import stats

from backend.services.causal_inference.methods.base_method import BaseCausalMethod

logger = logging.getLogger(__name__)


class PSM(BaseCausalMethod):
    """
    Propensity Score Matching method.
    
    Estimates causal effects by:
    1. Estimating propensity scores (probability of treatment)
    2. Matching treated units with similar control units
    3. Comparing outcomes between matched pairs
    """
    
    def __init__(self, n_neighbors: int = 1, caliper: float = 0.25):
        """
        Initialize PSM method.
        
        Args:
            n_neighbors: Number of neighbors for matching
            caliper: Maximum distance for matching (standard deviations)
        """
        self.n_neighbors = n_neighbors
        self.caliper = caliper
    
    def estimate(
        self,
        treatment: List[str],
        outcome: str,
        confounders: List[str],
        data: pd.DataFrame
    ) -> Dict[str, Any]:
        """
        Estimate causal effect using Propensity Score Matching.
        
        Args:
            treatment: Treatment variables
            outcome: Outcome variable
            confounders: Confounders for propensity score estimation
            data: Data for estimation
            
        Returns:
            Dictionary with estimated effects and confidence intervals
        """
        self.validate_inputs(treatment, outcome, data)
        
        try:
            # Assume first treatment variable is the main treatment
            treatment_var = treatment[0]
            
            # Convert treatment to binary if needed
            if data[treatment_var].dtype not in ['int64', 'bool']:
                unique_values = data[treatment_var].unique()
                if len(unique_values) == 2:
                    data = data.copy()
                    data['treatment_binary'] = (data[treatment_var] == unique_values[1]).astype(int)
                else:
                    median_treatment = data[treatment_var].median()
                    data = data.copy()
                    data['treatment_binary'] = (data[treatment_var] > median_treatment).astype(int)
            else:
                data = data.copy()
                data['treatment_binary'] = data[treatment_var].astype(int)
            
            # Prepare confounders (use all numeric columns if not specified)
            if not confounders:
                confounders = [
                    col for col in data.columns
                    if col not in [treatment_var, outcome, 'treatment_binary']
                    and data[col].dtype in ['int64', 'float64']
                ]
            
            # Filter out non-numeric confounders
            confounders = [
                col for col in confounders
                if col in data.columns and data[col].dtype in ['int64', 'float64']
            ]
            
            if not confounders:
                logger.warning("No valid confounders found - using intercept only")
                confounders = []
            
            # Estimate propensity scores
            propensity_scores = self._estimate_propensity_scores(
                data, confounders
            )
            
            data['propensity_score'] = propensity_scores
            
            # Perform matching
            matched_pairs = self._match_units(data)
            
            if len(matched_pairs) == 0:
                logger.warning("No matched pairs found")
                return {
                    'effects': {treatment_var: 0.0},
                    'confidence_intervals': {treatment_var: (0.0, 0.0)},
                    'confidence': 0.1,
                    'method': 'propensity_score_matching'
                }
            
            # Calculate average treatment effect on treated (ATT)
            treated_outcomes = []
            control_outcomes = []
            
            for treated_idx, control_idx in matched_pairs:
                treated_outcomes.append(data.iloc[treated_idx][outcome])
                control_outcomes.append(data.iloc[control_idx][outcome])
            
            treated_outcomes = np.array(treated_outcomes)
            control_outcomes = np.array(control_outcomes)
            
            # Average Treatment Effect on Treated (ATT)
            att = np.mean(treated_outcomes - control_outcomes)
            
            # Standard error
            differences = treated_outcomes - control_outcomes
            se_att = np.std(differences) / np.sqrt(len(differences))
            
            # Confidence interval (95%)
            z_score = 1.96
            ci_lower = att - z_score * se_att
            ci_upper = att + z_score * se_att
            
            # P-value
            if se_att > 0:
                t_stat = att / se_att
                p_value = 2 * (1 - stats.norm.cdf(abs(t_stat)))
                confidence = 1 - p_value
            else:
                p_value = 1.0
                confidence = 0.5
            
            logger.info(f"PSM estimated ATT: {att:.3f} (95% CI: [{ci_lower:.3f}, {ci_upper:.3f}])")
            
            return {
                'effects': {treatment_var: float(att)},
                'confidence_intervals': {treatment_var: (float(ci_lower), float(ci_upper))},
                'confidence': float(min(0.95, max(0.1, confidence))),
                'p_value': float(p_value),
                'n_matched': len(matched_pairs),
                'method': 'propensity_score_matching'
            }
            
        except Exception as e:
            logger.error(f"Error in PSM estimation: {e}")
            return {
                'effects': {treatment_var: 0.0},
                'confidence_intervals': {treatment_var: (0.0, 0.0)},
                'confidence': 0.1,
                'method': 'propensity_score_matching'
            }
    
    def _estimate_propensity_scores(
        self,
        data: pd.DataFrame,
        confounders: List[str]
    ) -> np.ndarray:
        """Estimate propensity scores using logistic regression."""
        if not confounders:
            # Intercept only
            X = np.ones((len(data), 1))
        else:
            X = data[confounders].values
            # Add intercept
            X = np.column_stack([np.ones(len(data)), X])
        
        y = data['treatment_binary'].values
        
        # Fit logistic regression
        model = LogisticRegression(max_iter=1000, solver='lbfgs')
        model.fit(X, y)
        
        # Predict propensity scores
        propensity_scores = model.predict_proba(X)[:, 1]
        
        return propensity_scores
    
    def _match_units(self, data: pd.DataFrame) -> List[tuple]:
        """
        Match treated units with control units based on propensity scores.
        
        Uses nearest neighbor matching with caliper.
        """
        treated_indices = data[data['treatment_binary'] == 1].index.tolist()
        control_indices = data[data['treatment_binary'] == 0].index.tolist()
        
        matched_pairs = []
        matched_controls = set()
        
        # Calculate caliper distance
        propensity_scores = data['propensity_score'].values
        std_ps = np.std(propensity_scores)
        caliper_distance = self.caliper * std_ps
        
        for treated_idx in treated_indices:
            treated_ps = data.loc[treated_idx, 'propensity_score']
            
            # Find nearest control units
            distances = []
            for control_idx in control_indices:
                if control_idx in matched_controls:
                    continue
                
                control_ps = data.loc[control_idx, 'propensity_score']
                distance = abs(treated_ps - control_ps)
                
                if distance <= caliper_distance:
                    distances.append((distance, control_idx))
            
            if distances:
                # Sort by distance and take nearest neighbors
                distances.sort(key=lambda x: x[0])
                for i in range(min(self.n_neighbors, len(distances))):
                    control_idx = distances[i][1]
                    matched_pairs.append((treated_idx, control_idx))
                    matched_controls.add(control_idx)
        
        return matched_pairs

