"""Causal Inference Engine - Explains WHY, not just WHAT."""
from typing import Dict, List, Any, Optional, Tuple
import logging
import pandas as pd
import numpy as np
from dataclasses import dataclass
from datetime import datetime

from causal_inference.methods.did import DID
from causal_inference.methods.psm import PSM
from causal_inference.methods.iv import IV
from causal_inference.methods.granger import GrangerTest
from causal_inference.methods.pc_algorithm import PC
from causal_inference.graph import CausalGraphBuilder
from causal_inference.explanation import ExplanationGenerator
from causal_inference.counterfactual import CounterfactualGenerator

logger = logging.getLogger(__name__)


@dataclass
class CausalExplanation:
    """Causal explanation for an anomaly."""
    anomaly_id: str
    metric: str
    timestamp: datetime
    causal_factors: List[Dict[str, Any]]  # Factors that caused the anomaly
    causal_effects: Dict[str, float]  # Estimated causal effects
    confidence_intervals: Dict[str, Tuple[float, float]]  # CI for each effect
    confounders: List[str]  # Identified confounders
    causal_graph: Dict[str, Any]  # Causal graph structure
    explanation: str  # Human-readable explanation
    counterfactuals: List[Dict[str, Any]]  # Counterfactual scenarios
    method_used: str  # Which method was used


class CausalInferenceEngine:
    """
    Causal Inference Engine - The KEY differentiator.
    
    Explains WHY anomalies occur, not just WHAT they are.
    
    Uses multiple causal inference methods:
    - Difference-in-Differences (DID)
    - Propensity Score Matching (PSM)
    - Instrumental Variables (IV)
    - Granger Causality
    - PC Algorithm (causal graph discovery)
    """
    
    def __init__(
        self,
        enable_dowhy: bool = True,
        enable_econml: bool = True,
        enable_causalnex: bool = True,
        enable_tigramite: bool = True
    ):
        """
        Initialize causal inference engine.
        
        Args:
            enable_dowhy: Enable DoWhy library integration
            enable_econml: Enable EconML for heterogeneous effects
            enable_causalnex: Enable CausalNex for Bayesian networks
            enable_tigramite: Enable Tigramite for time series discovery
        """
        # Initialize causal inference methods
        self.methods = {
            'difference_in_differences': DID(),
            'propensity_score_matching': PSM(),
            'instrumental_variables': IV(),
            'granger_causality': GrangerTest(),
            'pc_algorithm': PC()
        }
        
        # Causal graph builder
        self.graph_builder = CausalGraphBuilder()
        
        # Explanation generator
        self.explanation_generator = ExplanationGenerator()
        
        # Counterfactual generator
        self.counterfactual_generator = CounterfactualGenerator()
        
        # Library flags
        self.enable_dowhy = enable_dowhy
        self.enable_econml = enable_econml
        self.enable_causalnex = enable_causalnex
        self.enable_tigramite = enable_tigramite
        
        logger.info("Initialized CausalInferenceEngine with 5 methods")
    
    def explain_anomaly(
        self,
        anomaly: Any,
        context_data: pd.DataFrame,
        treatment_variables: Optional[List[str]] = None,
        outcome_variable: Optional[str] = None
    ) -> CausalExplanation:
        """
        Explain an anomaly using causal inference.
        
        Args:
            anomaly: Anomaly result from detection engine
            context_data: Contextual data around the anomaly
            treatment_variables: Variables that might have caused the anomaly
            outcome_variable: Outcome variable (the anomalous metric)
            
        Returns:
            CausalExplanation with causal factors, effects, and explanation
        """
        logger.info(f"Explaining anomaly: {anomaly.metric_name if hasattr(anomaly, 'metric_name') else 'unknown'}")
        
        # Extract key information from anomaly
        metric_name = getattr(anomaly, 'metric_name', 'value')
        if outcome_variable is None:
            outcome_variable = metric_name
        
        # Build causal graph from context data
        causal_graph = self.discover_causal_structure(context_data)
        
        # Identify confounders
        confounders = self.identify_confounders(
            causal_graph,
            treatment=treatment_variables or [],
            outcome=outcome_variable
        )
        
        # Estimate causal effects using multiple methods
        effects = self.estimate_effects(
            treatment=treatment_variables or self._identify_treatments(causal_graph, outcome_variable),
            outcome=outcome_variable,
            confounders=confounders,
            data=context_data
        )
        
        # Generate counterfactual scenarios
        counterfactuals = self.counterfactual_generator.generate(
            data=context_data,
            treatment=effects.get('primary_treatment'),
            outcome=outcome_variable,
            causal_effects=effects
        )
        
        # Generate human-readable explanation
        explanation = self.explanation_generator.generate(
            anomaly=anomaly,
            causal_effects=effects,
            confounders=confounders,
            causal_graph=causal_graph,
            counterfactuals=counterfactuals
        )
        
        # Create causal explanation
        causal_explanation = CausalExplanation(
            anomaly_id=getattr(anomaly, 'id', str(datetime.now())),
            metric=metric_name,
            timestamp=getattr(anomaly, 'timestamp', datetime.now()),
            causal_factors=self._extract_causal_factors(effects),
            causal_effects=effects.get('effects', {}),
            confidence_intervals=effects.get('confidence_intervals', {}),
            confounders=confounders,
            causal_graph=causal_graph,
            explanation=explanation,
            counterfactuals=counterfactuals,
            method_used=effects.get('method', 'ensemble')
        )
        
        return causal_explanation
    
    def discover_causal_structure(
        self,
        data: pd.DataFrame,
        method: str = 'pc_algorithm'
    ) -> Dict[str, Any]:
        """
        Discover causal structure from data.
        
        Args:
            data: Data for causal discovery
            method: Method to use ('pc_algorithm', 'granger', 'causalnex')
            
        Returns:
            Causal graph structure
        """
        logger.info(f"Discovering causal structure using {method}")
        
        if method == 'pc_algorithm':
            graph = self.methods['pc_algorithm'].discover_graph(data)
        elif method == 'granger':
            # Use Granger causality for time series
            graph = self.methods['granger_causality'].discover_graph(data)
        else:
            # Use PC algorithm as default
            graph = self.methods['pc_algorithm'].discover_graph(data)
        
        # Build graph structure using graph builder
        causal_graph = self.graph_builder.build_graph(
            data=data,
            discovered_edges=graph.get('edges', [])
        )
        
        return causal_graph
    
    def identify_confounders(
        self,
        causal_graph: Dict[str, Any],
        treatment: List[str],
        outcome: str
    ) -> List[str]:
        """
        Identify confounders from causal graph.
        
        Confounders are variables that affect both treatment and outcome.
        
        Args:
            causal_graph: Causal graph structure
            treatment: Treatment variables
            outcome: Outcome variable
            
        Returns:
            List of confounder variable names
        """
        logger.info(f"Identifying confounders for treatment={treatment}, outcome={outcome}")
        
        confounders = []
        
        # Extract graph structure
        nodes = causal_graph.get('nodes', [])
        edges = causal_graph.get('edges', [])
        
        # Find nodes that have paths to both treatment and outcome
        for node in nodes:
            node_name = node.get('name', '')
            
            # Skip if node is treatment or outcome itself
            if node_name in treatment or node_name == outcome:
                continue
            
            # Check if node has edges to treatment variables and outcome
            has_path_to_treatment = any(
                edge.get('target') in treatment or edge.get('source') == node_name
                for edge in edges
            )
            
            has_path_to_outcome = any(
                edge.get('target') == outcome or edge.get('source') == node_name
                for edge in edges
            )
            
            if has_path_to_treatment and has_path_to_outcome:
                confounders.append(node_name)
        
        logger.info(f"Identified {len(confounders)} confounders: {confounders}")
        
        return confounders
    
    def estimate_effects(
        self,
        treatment: List[str],
        outcome: str,
        confounders: List[str],
        data: pd.DataFrame,
        method: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Estimate causal effects using multiple methods.
        
        Args:
            treatment: Treatment variables
            outcome: Outcome variable
            confounders: Confounders to adjust for
            data: Data for estimation
            method: Specific method to use (None = ensemble)
            
        Returns:
            Dictionary with estimated effects, confidence intervals, and method used
        """
        logger.info(f"Estimating causal effects: treatment={treatment}, outcome={outcome}")
        
        if method:
            # Use specific method
            return self._estimate_with_method(
                method=method,
                treatment=treatment,
                outcome=outcome,
                confounders=confounders,
                data=data
            )
        else:
            # Use ensemble of methods
            results = {}
            
            for method_name, method_instance in self.methods.items():
                try:
                    result = self._estimate_with_method(
                        method=method_name,
                        treatment=treatment,
                        outcome=outcome,
                        confounders=confounders,
                        data=data
                    )
                    results[method_name] = result
                except Exception as e:
                    logger.warning(f"Method {method_name} failed: {e}")
                    continue
            
            # Aggregate results from multiple methods
            return self._aggregate_results(results, treatment, outcome)
    
    def _estimate_with_method(
        self,
        method: str,
        treatment: List[str],
        outcome: str,
        confounders: List[str],
        data: pd.DataFrame
    ) -> Dict[str, Any]:
        """Estimate effects using a specific method."""
        method_instance = self.methods.get(method)
        
        if not method_instance:
            raise ValueError(f"Unknown method: {method}")
        
        return method_instance.estimate(
            treatment=treatment,
            outcome=outcome,
            confounders=confounders,
            data=data
        )
    
    def _aggregate_results(
        self,
        results: Dict[str, Dict[str, Any]],
        treatment: List[str],
        outcome: str
    ) -> Dict[str, Any]:
        """
        Aggregate results from multiple methods.
        
        Uses weighted average based on method confidence.
        """
        if not results:
            return {
                'effects': {},
                'confidence_intervals': {},
                'method': 'none',
                'primary_treatment': treatment[0] if treatment else None
            }
        
        # Aggregate effects
        aggregated_effects = {}
        aggregated_cis = {}
        
        for method_name, result in results.items():
            effects = result.get('effects', {})
            confidence_intervals = result.get('confidence_intervals', {})
            method_confidence = result.get('confidence', 0.5)
            
            # Weight by method confidence
            weight = method_confidence / sum(
                r.get('confidence', 0.5) for r in results.values()
            )
            
            for var, effect in effects.items():
                if var not in aggregated_effects:
                    aggregated_effects[var] = 0.0
                aggregated_effects[var] += effect * weight
        
        # Aggregate confidence intervals (use widest for conservative estimate)
        for method_name, result in results.items():
            confidence_intervals = result.get('confidence_intervals', {})
            for var, ci in confidence_intervals.items():
                if var not in aggregated_cis:
                    aggregated_cis[var] = ci
                else:
                    # Use widest interval
                    current_width = aggregated_cis[var][1] - aggregated_cis[var][0]
                    new_width = ci[1] - ci[0]
                    if new_width > current_width:
                        aggregated_cis[var] = ci
        
        # Determine primary treatment (highest absolute effect)
        primary_treatment = max(
            aggregated_effects.items(),
            key=lambda x: abs(x[1])
        )[0] if aggregated_effects else (treatment[0] if treatment else None)
        
        return {
            'effects': aggregated_effects,
            'confidence_intervals': aggregated_cis,
            'method': 'ensemble',
            'primary_treatment': primary_treatment,
            'individual_results': results
        }
    
    def _identify_treatments(
        self,
        causal_graph: Dict[str, Any],
        outcome: str
    ) -> List[str]:
        """
        Identify potential treatment variables from causal graph.
        
        Finds all variables that have causal edges pointing to the outcome
        variable. These represent potential causes of the outcome.
        
        Args:
            causal_graph: Causal graph structure with nodes and edges
            outcome: Outcome variable name
            
        Returns:
            List of treatment variable names that may affect the outcome
        """
        edges = causal_graph.get('edges', [])
        
        treatments = []
        for edge in edges:
            if edge.get('target') == outcome:
                source = edge.get('source')
                if source and source not in treatments:
                    treatments.append(source)
        
        return treatments
    
    def _extract_causal_factors(
        self,
        effects: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Extract causal factors from estimated effects.
        
        Converts effect estimates and confidence intervals into a structured
        list of causal factors, sorted by effect magnitude.
        
        Args:
            effects: Dictionary containing effect estimates and confidence intervals
                    Expected keys: 'effects', 'confidence_intervals'
            
        Returns:
            List of dictionaries, each containing:
            - variable: Variable name
            - effect: Estimated causal effect
            - confidence_interval: Confidence interval tuple
            - significant: Whether effect is statistically significant
            Sorted by absolute effect size (largest first)
        """
        causal_effects = effects.get('effects', {})
        confidence_intervals = effects.get('confidence_intervals', {})
        
        factors = []
        for var, effect in causal_effects.items():
            # Default CI if not provided (10% of effect)
            ci = confidence_intervals.get(
                var, 
                (effect - effect * 0.1, effect + effect * 0.1)
            )
            
            # Effect is significant if CI doesn't include 0
            is_significant = ci[0] > 0 or ci[1] < 0
            
            factors.append({
                'variable': var,
                'effect': effect,
                'confidence_interval': ci,
                'significant': is_significant
            })
        
        # Sort by absolute effect size (most impactful first)
        factors.sort(key=lambda x: abs(x['effect']), reverse=True)
        
        return factors

