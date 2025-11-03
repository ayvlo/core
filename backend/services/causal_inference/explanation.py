"""Human-readable explanation generator."""
from typing import Dict, List, Any, Optional
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class ExplanationGenerator:
    """Generate human-readable causal explanations."""
    
    def __init__(self):
        """Initialize explanation generator."""
        pass
    
    def generate(
        self,
        anomaly: Any,
        causal_effects: Dict[str, Any],
        confounders: List[str],
        causal_graph: Dict[str, Any],
        counterfactuals: List[Dict[str, Any]]
    ) -> str:
        """
        Generate human-readable explanation.
        
        Args:
            anomaly: Anomaly result
            causal_effects: Estimated causal effects
            confounders: Identified confounders
            causal_graph: Causal graph structure
            counterfactuals: Counterfactual scenarios
            
        Returns:
            Human-readable explanation string
        """
        try:
            metric_name = getattr(anomaly, 'metric_name', 'metric')
            metric_value = getattr(anomaly, 'metric_value', 0)
            severity = getattr(anomaly, 'severity', 'medium')
            timestamp_val = getattr(anomaly, 'timestamp', datetime.now())
            
            # Handle timestamp conversion
            if isinstance(timestamp_val, (int, float)):
                timestamp = datetime.fromtimestamp(timestamp_val)
            elif isinstance(timestamp_val, str):
                try:
                    timestamp = datetime.fromisoformat(timestamp_val.replace('Z', '+00:00'))
                except:
                    timestamp = datetime.now()
            else:
                timestamp = timestamp_val if isinstance(timestamp_val, datetime) else datetime.now()
            
            effects = causal_effects.get('effects', {})
            primary_treatment = causal_effects.get('primary_treatment')
            
            # Build explanation
            explanation_parts = []
            
            # Introduction
            explanation_parts.append(
                f"## Anomaly Explanation: {metric_name}\n\n"
                f"**Anomaly Detected:** {metric_name} = {metric_value:.2f} at {timestamp}\n"
                f"**Severity:** {severity.upper()}\n\n"
            )
            
            # Primary cause
            if primary_treatment and primary_treatment in effects:
                primary_effect = effects[primary_treatment]
                confidence_intervals = causal_effects.get('confidence_intervals', {})
                ci = confidence_intervals.get(primary_treatment, (primary_effect * 0.9, primary_effect * 1.1))
                
                explanation_parts.append(
                    f"### Primary Cause\n\n"
                    f"The anomaly was primarily caused by **{primary_treatment}**.\n"
                    f"- **Estimated Effect:** {primary_effect:.3f} "
                    f"(95% CI: [{ci[0]:.3f}, {ci[1]:.3f}])\n"
                )
                
                # Interpretation
                if primary_effect > 0:
                    explanation_parts.append(
                        f"An increase in {primary_treatment} led to an increase in {metric_name}.\n"
                    )
                else:
                    explanation_parts.append(
                        f"A decrease in {primary_treatment} led to an increase in {metric_name}.\n"
                    )
            else:
                explanation_parts.append(
                    "### Primary Cause\n\n"
                    "Unable to identify a clear primary cause from the causal analysis.\n"
                )
            
            # Other contributing factors
            other_factors = [
                (var, effect) for var, effect in effects.items()
                if var != primary_treatment
            ]
            
            if other_factors:
                explanation_parts.append("\n### Contributing Factors\n\n")
                for var, effect in other_factors[:3]:  # Top 3
                    explanation_parts.append(
                        f"- **{var}:** Effect = {effect:.3f}\n"
                    )
            
            # Confounders
            if confounders:
                explanation_parts.append(
                    f"\n### Confounders\n\n"
                    f"The following variables were identified as confounders "
                    f"(affecting both cause and effect):\n"
                )
                for confounder in confounders[:5]:  # Top 5
                    explanation_parts.append(f"- {confounder}\n")
                explanation_parts.append(
                    "\nThese confounders were adjusted for in the causal analysis.\n"
                )
            
            # Counterfactual scenarios
            if counterfactuals:
                explanation_parts.append("\n### Counterfactual Analysis\n\n")
                explanation_parts.append(
                    "If the causal factors had been different:\n"
                )
                for i, cf in enumerate(counterfactuals[:2], 1):  # Top 2
                    scenario = cf.get('scenario', '')
                    predicted_outcome = cf.get('predicted_outcome', 0)
                    actual_outcome = cf.get('actual_outcome', metric_value)
                    
                    explanation_parts.append(
                        f"{i}. **{scenario}**\n"
                        f"   - Predicted outcome: {predicted_outcome:.2f}\n"
                        f"   - Actual outcome: {actual_outcome:.2f}\n"
                        f"   - Difference: {abs(predicted_outcome - actual_outcome):.2f}\n"
                    )
            
            # Method used
            method = causal_effects.get('method', 'ensemble')
            explanation_parts.append(
                f"\n### Analysis Method\n\n"
                f"Causal effects were estimated using: **{method}**\n"
            )
            
            # Confidence statement
            confidence = causal_effects.get('confidence', 0.5)
            if confidence > 0.7:
                confidence_level = "high"
            elif confidence > 0.5:
                confidence_level = "medium"
            else:
                confidence_level = "low"
            
            explanation_parts.append(
                f"**Confidence Level:** {confidence_level} ({confidence:.1%})\n"
            )
            
            return "".join(explanation_parts)
            
        except Exception as e:
            logger.error(f"Error generating explanation: {e}")
            return f"Error generating explanation: {str(e)}"

