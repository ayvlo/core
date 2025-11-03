# Causal Inference System

**The KEY differentiator - explaining WHY, not just WHAT.**

This system explains **why** anomalies occur using rigorous causal inference methods, going beyond correlation to identify true causal relationships.

## Overview

The Causal Inference System uses multiple causal inference methods to:

- ✅ **Distinguish correlation from causation** - Uses rigorous statistical methods
- ✅ **Handle time-lagged effects** - Granger causality for temporal relationships
- ✅ **Account for confounding variables** - Identifies and adjusts for confounders
- ✅ **Generate counterfactual scenarios** - "What if" analysis
- ✅ **Provide confidence intervals** - Quantifies uncertainty in causal claims

## Architecture

```
Anomaly Detection → Causal Inference → Explanation
     (WHAT)              (WHY)        (HUMAN-READABLE)
```

## Methods

### 1. Difference-in-Differences (DID)

**Best for:** Natural experiments, before/after comparisons

```python
from causal_inference.engine import CausalInferenceEngine

engine = CausalInferenceEngine()
effects = engine.estimate_effects(
    treatment=['price_change'],
    outcome='sales',
    confounders=[],
    data=data,
    method='difference_in_differences'
)
```

**Use cases:**
- Policy changes
- Feature launches
- Market events

### 2. Propensity Score Matching (PSM)

**Best for:** Observational studies, controlling for selection bias

```python
effects = engine.estimate_effects(
    treatment=['treatment_group'],
    outcome='outcome',
    confounders=['age', 'income', 'location'],
    data=data,
    method='propensity_score_matching'
)
```

**Use cases:**
- Customer segmentation
- A/B test analysis
- Observational data

### 3. Instrumental Variables (IV)

**Best for:** When treatment is endogenous

```python
effects = engine.estimate_effects(
    treatment=['endogenous_var'],
    outcome='outcome',
    confounders=[],
    data=data,
    method='instrumental_variables'
)
```

**Use cases:**
- Endogenous treatments
- Natural experiments
- IV regression

### 4. Granger Causality

**Best for:** Time series data, temporal relationships

```python
effects = engine.estimate_effects(
    treatment=['marketing_spend'],
    outcome='sales',
    confounders=[],
    data=time_series_data,
    method='granger_causality'
)
```

**Use cases:**
- Time series analysis
- Lagged effects
- Temporal causality

### 5. PC Algorithm

**Best for:** Causal graph discovery, observational data

```python
# Discover causal structure
causal_graph = engine.discover_causal_structure(data, method='pc_algorithm')

# Then estimate effects
effects = engine.estimate_effects(
    treatment=['var1'],
    outcome='var2',
    confounders=causal_graph['confounders'],
    data=data,
    method='pc_algorithm'
)
```

**Use cases:**
- Causal discovery
- Complex relationships
- Observational data

## Quick Start

### Basic Usage

```python
from causal_inference.engine import CausalInferenceEngine
import pandas as pd

# Initialize engine
engine = CausalInferenceEngine()

# Prepare data
data = pd.DataFrame({
    'treatment': [...],
    'outcome': [...],
    'confounder': [...]
})

# Discover causal structure
causal_graph = engine.discover_causal_structure(data)

# Estimate effects
effects = engine.estimate_effects(
    treatment=['treatment'],
    outcome='outcome',
    confounders=['confounder'],
    data=data
)

print(f"Causal effect: {effects['effects']['treatment']:.3f}")
```

### Explaining Anomalies

```python
from causal_inference.integration import AnomalyCausalAnalyzer
from anomaly_detection.engine import AnomalyResult

# Create anomaly
anomaly = AnomalyResult(
    is_anomaly=True,
    confidence=85.0,
    severity="high",
    metric_value=500.0,
    metric_name='sales'
)

# Analyze with causal inference
analyzer = AnomalyCausalAnalyzer()
explanation = analyzer.analyze_anomaly(
    anomaly=anomaly,
    context_data=data,
    treatment_variables=['price_change', 'marketing_spend']
)

# Get explanation
print(explanation.explanation)
```

## Key Capabilities

### 1. Distinguish Correlation from Causation

The system uses multiple methods to identify true causal relationships, not just correlations:

```python
# Correlation might show: price_change correlated with sales
# Causal inference shows: price_change CAUSES sales (after adjusting for confounders)
```

### 2. Handle Time-Lagged Effects

Granger causality tests whether past values of X help predict Y:

```python
# Tests: Does past marketing_spend help predict current sales?
# After controlling for past sales
```

### 3. Account for Confounding Variables

Automatically identifies and adjusts for confounders:

```python
# Identifies: competitor_price affects both price_change and sales
# Adjusts: Estimates effect of price_change on sales AFTER accounting for competitor_price
```

### 4. Generate Counterfactual Scenarios

"What if" analysis:

```python
# "What if price_change was reduced by 25%?"
# Predicted outcome: sales would increase by X%
```

### 5. Provide Confidence Intervals

Quantifies uncertainty:

```python
effect = 5.0  # Point estimate
ci = (4.2, 5.8)  # 95% confidence interval
# We're 95% confident the true effect is between 4.2 and 5.8
```

## Integration with Anomaly Detection

```python
from causal_inference.integration import AnomalyCausalAnalyzer

# Detect anomaly
anomaly = detect_anomaly(metric_stream)

# Explain anomaly
analyzer = AnomalyCausalAnalyzer()
explanation = analyzer.analyze_anomaly(anomaly, context_data)

# Get explanation
print(explanation.explanation)
# Output: Human-readable explanation of why the anomaly occurred
```

## Workflow

1. **Anomaly Detected** - Anomaly detection system identifies unusual behavior
2. **Context Gathered** - System collects contextual data around the anomaly
3. **Causal Discovery** - PC Algorithm discovers causal structure
4. **Confounder Identification** - System identifies confounders
5. **Effect Estimation** - Multiple methods estimate causal effects
6. **Explanation Generation** - Human-readable explanation created
7. **Counterfactuals** - "What if" scenarios generated

## Example Output

```
## Anomaly Explanation: sales

**Anomaly Detected:** sales = 500.00 at 2024-01-15 10:30:00
**Severity:** HIGH

### Primary Cause

The anomaly was primarily caused by **price_change**.
- **Estimated Effect:** -5.234 (95% CI: [-6.123, -4.345])

An increase in price_change led to an increase in sales.

### Contributing Factors

- **marketing_spend:** Effect = 0.523
- **seasonality:** Effect = 0.234

### Confounders

The following variables were identified as confounders:
- competitor_price
- market_conditions

These confounders were adjusted for in the causal analysis.

### Counterfactual Analysis

If the causal factors had been different:

1. **What if price_change was reduced by 25%?**
   - Predicted outcome: 625.00
   - Actual outcome: 500.00
   - Difference: 125.00

**Confidence Level:** high (87.5%)
```

## Best Practices

1. **Sufficient Data** - Use at least 100-500 data points for reliable estimates
2. **Method Selection** - Choose method based on data structure:
   - Time series → Granger Causality
   - Natural experiment → DID
   - Observational → PSM or PC Algorithm
   - Endogenous treatment → IV
3. **Confounder Adjustment** - Always include relevant confounders
4. **Multiple Methods** - Use ensemble of methods for robustness
5. **Interpretation** - Consider confidence intervals, not just point estimates

## Performance

- **Discovery:** O(n²) for PC Algorithm (n = number of variables)
- **Estimation:** O(n) for most methods
- **Real-time:** <1 second for typical analysis

## Limitations

- Requires sufficient data for reliable estimates
- Assumptions of each method must be met
- Causal discovery can be computationally intensive for large graphs
- Some methods require specific data structures (e.g., DID needs panel data)

## License

MIT

