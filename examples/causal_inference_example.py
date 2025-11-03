"""Example usage of causal inference system."""
import logging
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from causal_inference.engine import CausalInferenceEngine
from causal_inference.integration import AnomalyCausalAnalyzer
from anomaly_detection.engine import AnomalyResult
from anomaly_detection.detectors.base_detector import BaseDetector

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def generate_sample_data(n_points: int = 500) -> pd.DataFrame:
    """Generate sample data with causal relationships."""
    dates = pd.date_range(start='2024-01-01', periods=n_points, freq='H')
    
    # Create causal structure:
    # - price_change -> sales (negative effect)
    # - marketing_spend -> sales (positive effect)
    # - seasonality -> sales (seasonal effect)
    # - competitor_price -> price_change (confounder)
    
    # Base variables
    np.random.seed(42)
    competitor_price = 100 + np.random.randn(n_points) * 5
    seasonality = 10 * np.sin(2 * np.pi * np.arange(n_points) / 24)  # Daily cycle
    marketing_spend = 1000 + np.random.randn(n_points) * 200
    
    # Price change affected by competitor price
    price_change = 0.5 * competitor_price + np.random.randn(n_points) * 2 - 50
    
    # Sales affected by price, marketing, seasonality
    sales = (
        1000
        - 5 * price_change  # Negative effect: higher price = lower sales
        + 0.5 * marketing_spend  # Positive effect: more marketing = more sales
        + seasonality
        + np.random.randn(n_points) * 50  # Noise
    )
    
    # Create DataFrame
    df = pd.DataFrame({
        'timestamp': dates,
        'sales': sales,
        'price_change': price_change,
        'marketing_spend': marketing_spend,
        'competitor_price': competitor_price,
        'seasonality': seasonality
    })
    
    return df


def example_basic_causal_inference():
    """Example: Basic causal inference."""
    logger.info("=" * 60)
    logger.info("Example 1: Basic Causal Inference")
    logger.info("=" * 60)
    
    # Generate sample data
    data = generate_sample_data(500)
    
    # Initialize causal inference engine
    engine = CausalInferenceEngine()
    
    # Discover causal structure
    causal_graph = engine.discover_causal_structure(data)
    logger.info(f"\nDiscovered {len(causal_graph['edges'])} causal edges:")
    for edge in causal_graph['edges'][:5]:
        logger.info(f"  {edge['source']} -> {edge['target']} (correlation: {edge.get('correlation', 0):.3f})")
    
    # Identify confounders
    confounders = engine.identify_confounders(
        causal_graph=causal_graph,
        treatment=['price_change'],
        outcome='sales'
    )
    logger.info(f"\nIdentified confounders: {confounders}")
    
    # Estimate causal effects
    effects = engine.estimate_effects(
        treatment=['price_change'],
        outcome='sales',
        confounders=confounders,
        data=data
    )
    
    logger.info(f"\nEstimated causal effects:")
    for var, effect in effects.get('effects', {}).items():
        ci = effects.get('confidence_intervals', {}).get(var, (0, 0))
        logger.info(f"  {var}: {effect:.3f} (95% CI: [{ci[0]:.3f}, {ci[1]:.3f}])")
    
    logger.info(f"\nMethod used: {effects.get('method', 'unknown')}")
    logger.info(f"Confidence: {effects.get('confidence', 0):.2%}")


def example_anomaly_explanation():
    """Example: Explaining an anomaly using causal inference."""
    logger.info("=" * 60)
    logger.info("Example 2: Explaining Anomaly with Causal Inference")
    logger.info("=" * 60)
    
    # Generate data
    data = generate_sample_data(500)
    
    # Create synthetic anomaly
    anomaly = AnomalyResult(
        is_anomaly=True,
        confidence=85.0,
        severity="high",
        model_votes={'prophet': True, 'statistical': True},
        model_confidences={'prophet': 0.9, 'statistical': 0.8},
        timestamp=datetime.now(),
        metric_value=500.0,  # Unusually low sales
        metric_name='sales'
    )
    
    # Initialize analyzer
    analyzer = AnomalyCausalAnalyzer()
    
    # Analyze anomaly
    explanation = analyzer.analyze_anomaly(
        anomaly=anomaly,
        context_data=data,
        treatment_variables=['price_change', 'marketing_spend']
    )
    
    # Display explanation
    logger.info("\n" + explanation.explanation)
    
    # Display causal factors
    logger.info("\nCausal Factors:")
    for i, factor in enumerate(explanation.causal_factors[:3], 1):
        logger.info(
            f"{i}. {factor['variable']}: "
            f"Effect = {factor['effect']:.3f}, "
            f"Significant = {factor['significant']}"
        )
    
    # Display counterfactuals
    logger.info("\nCounterfactual Scenarios:")
    for i, cf in enumerate(explanation.counterfactuals[:2], 1):
        logger.info(
            f"{i}. {cf['scenario']}\n"
            f"   Predicted outcome: {cf['predicted_outcome']:.2f}\n"
            f"   Actual outcome: {cf['actual_outcome']:.2f}\n"
            f"   Difference: {cf['difference']:.2f}"
        )


def example_method_comparison():
    """Example: Comparing different causal inference methods."""
    logger.info("=" * 60)
    logger.info("Example 3: Comparing Causal Inference Methods")
    logger.info("=" * 60)
    
    # Generate data
    data = generate_sample_data(500)
    
    # Add treatment indicator for DID
    data['treatment_group'] = (data.index > len(data) / 2).astype(int)
    data['time'] = (data.index > len(data) / 2).astype(int)
    
    engine = CausalInferenceEngine()
    
    methods = [
        'difference_in_differences',
        'propensity_score_matching',
        'instrumental_variables',
        'granger_causality',
        'pc_algorithm'
    ]
    
    results = {}
    
    for method in methods:
        try:
            logger.info(f"\nTesting {method}...")
            effects = engine._estimate_with_method(
                method=method,
                treatment=['price_change'],
                outcome='sales',
                confounders=['competitor_price'],
                data=data
            )
            results[method] = effects
            logger.info(
                f"  Effect: {effects['effects'].get('price_change', 0):.3f}, "
                f"Confidence: {effects.get('confidence', 0):.2%}"
            )
        except Exception as e:
            logger.error(f"  Error: {e}")
            results[method] = None
    
    # Compare results
    logger.info("\n" + "=" * 60)
    logger.info("Method Comparison:")
    logger.info("=" * 60)
    
    for method, result in results.items():
        if result:
            effect = result['effects'].get('price_change', 0)
            confidence = result.get('confidence', 0)
            logger.info(
                f"{method:30s}: "
                f"Effect = {effect:8.3f}, "
                f"Confidence = {confidence:6.2%}"
            )


if __name__ == "__main__":
    # Run examples
    example_basic_causal_inference()
    print("\n")
    
    example_anomaly_explanation()
    print("\n")
    
    example_method_comparison()

