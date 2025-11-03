"""Counterfactual scenario generator."""
from typing import Dict, List, Any, Optional
import logging
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression

logger = logging.getLogger(__name__)


class CounterfactualGenerator:
    """Generate counterfactual scenarios."""
    
    def __init__(self):
        """Initialize counterfactual generator."""
        pass
    
    def generate(
        self,
        data: pd.DataFrame,
        treatment: Optional[str],
        outcome: str,
        causal_effects: Dict[str, Any],
        n_scenarios: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Generate counterfactual scenarios.
        
        Args:
            data: Historical data
            treatment: Treatment variable (primary cause)
            outcome: Outcome variable
            causal_effects: Estimated causal effects
            n_scenarios: Number of counterfactual scenarios to generate
            
        Returns:
            List of counterfactual scenarios
        """
        try:
            effects = causal_effects.get('effects', {})
            
            if not treatment or treatment not in effects:
                # Use primary treatment if available
                treatment = causal_effects.get('primary_treatment')
            
            if not treatment or treatment not in data.columns:
                logger.warning("No treatment variable available for counterfactuals")
                return []
            
            counterfactuals = []
            
            # Get actual outcome value (most recent)
            actual_outcome = data[outcome].iloc[-1] if outcome in data.columns else 0
            
            # Get actual treatment value
            actual_treatment = data[treatment].iloc[-1] if treatment in data.columns else 0
            
            # Treatment effect
            treatment_effect = effects.get(treatment, 0.0)
            
            # Generate scenarios
            scenarios = [
                {
                    'name': 'What if treatment was reduced by 25%?',
                    'treatment_change': -0.25
                },
                {
                    'name': 'What if treatment was reduced by 50%?',
                    'treatment_change': -0.50
                },
                {
                    'name': 'What if treatment was increased by 25%?',
                    'treatment_change': 0.25
                },
                {
                    'name': 'What if treatment was at historical average?',
                    'treatment_change': 'average'
                },
                {
                    'name': 'What if treatment was at historical median?',
                    'treatment_change': 'median'
                }
            ]
            
            for scenario in scenarios[:n_scenarios]:
                # Calculate counterfactual treatment value
                if scenario['treatment_change'] == 'average':
                    counterfactual_treatment = data[treatment].mean()
                elif scenario['treatment_change'] == 'median':
                    counterfactual_treatment = data[treatment].median()
                else:
                    change = scenario['treatment_change']
                    counterfactual_treatment = actual_treatment * (1 + change)
                
                # Calculate predicted outcome
                treatment_diff = counterfactual_treatment - actual_treatment
                predicted_outcome = actual_outcome - (treatment_diff * treatment_effect)
                
                # Account for other factors (simplified)
                other_effects = sum(
                    effects.get(var, 0.0) for var in effects.keys() if var != treatment
                )
                
                # Adjust prediction (simplified linear approximation)
                if other_effects != 0:
                    predicted_outcome += other_effects * 0.1  # Small adjustment
                
                counterfactuals.append({
                    'scenario': scenario['name'],
                    'treatment_variable': treatment,
                    'actual_treatment_value': float(actual_treatment),
                    'counterfactual_treatment_value': float(counterfactual_treatment),
                    'treatment_change': float(counterfactual_treatment - actual_treatment),
                    'actual_outcome': float(actual_outcome),
                    'predicted_outcome': float(predicted_outcome),
                    'difference': float(predicted_outcome - actual_outcome),
                    'percentage_change': float((predicted_outcome - actual_outcome) / actual_outcome * 100) if actual_outcome != 0 else 0.0
                })
            
            logger.info(f"Generated {len(counterfactuals)} counterfactual scenarios")
            
            return counterfactuals
            
        except Exception as e:
            logger.error(f"Error generating counterfactuals: {e}")
            return []

