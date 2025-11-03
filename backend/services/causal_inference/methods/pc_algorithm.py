"""PC Algorithm for causal graph discovery."""
from typing import Dict, List, Any, Optional
import logging
import pandas as pd
import numpy as np
from itertools import combinations
from scipy.stats import pearsonr
from sklearn.linear_model import LinearRegression
import networkx as nx

from backend.services.causal_inference.methods.base_method import BaseCausalMethod

logger = logging.getLogger(__name__)


class PC(BaseCausalMethod):
    """
    PC Algorithm for causal graph discovery.
    
    Discovers causal structure from observational data using:
    1. Build complete undirected graph
    2. Remove edges based on conditional independence tests
    3. Orient edges using v-structures and orientation rules
    
    Simplified version using correlation and partial correlation.
    """
    
    def __init__(
        self,
        alpha: float = 0.05,
        max_conditioning_set_size: int = 3,
        use_partial_correlation: bool = True
    ):
        """
        Initialize PC Algorithm.
        
        Args:
            alpha: Significance level for independence tests
            max_conditioning_set_size: Maximum size of conditioning set
            use_partial_correlation: Use partial correlation for independence tests
        """
        self.alpha = alpha
        self.max_conditioning_set_size = max_conditioning_set_size
        self.use_partial_correlation = use_partial_correlation
    
    def estimate(
        self,
        treatment: List[str],
        outcome: str,
        confounders: List[str],
        data: pd.DataFrame
    ) -> Dict[str, Any]:
        """
        Estimate causal effect using discovered causal structure.
        
        Args:
            treatment: Treatment variables
            outcome: Outcome variable
            confounders: Confounders (from discovered graph)
            data: Data for estimation
            
        Returns:
            Dictionary with estimated effects
        """
        # Discover graph first
        graph = self.discover_graph(data)
        
        # Use discovered graph to identify confounders
        if not confounders:
            confounders = self._find_confounders_from_graph(
                graph, treatment[0], outcome
            )
        
        # Estimate effect using regression with confounders
        try:
            from sklearn.linear_model import LinearRegression
            
            treatment_var = treatment[0]
            
            # Prepare data
            X_vars = [treatment_var] + confounders
            X = data[X_vars].values
            X = np.column_stack([np.ones(len(X)), X])  # Add intercept
            y = data[outcome].values
            
            # Fit regression
            model = LinearRegression()
            model.fit(X, y)
            
            # Get coefficient for treatment (causal effect)
            effect = model.coef_[0] if len(model.coef_) > 0 else 0.0
            
            # Standard error (simplified)
            residuals = y - model.predict(X)
            mse = np.mean(residuals**2)
            
            # Variance of coefficient
            var_effect = mse / np.sum((data[treatment_var].values - np.mean(data[treatment_var].values))**2)
            se_effect = np.sqrt(var_effect) if var_effect > 0 else abs(effect) * 0.1
            
            # Confidence interval
            from scipy import stats
            z_score = 1.96
            ci_lower = effect - z_score * se_effect
            ci_upper = effect + z_score * se_effect
            
            # P-value
            if se_effect > 0:
                t_stat = effect / se_effect
                p_value = 2 * (1 - stats.norm.cdf(abs(t_stat)))
                confidence = 1 - p_value
            else:
                p_value = 1.0
                confidence = 0.5
            
            return {
                'effects': {treatment_var: float(effect)},
                'confidence_intervals': {treatment_var: (float(ci_lower), float(ci_upper))},
                'confidence': float(min(0.95, max(0.1, confidence))),
                'p_value': float(p_value),
                'method': 'pc_algorithm'
            }
            
        except Exception as e:
            logger.error(f"Error in PC algorithm estimation: {e}")
            return {
                'effects': {treatment_var: 0.0},
                'confidence_intervals': {treatment_var: (0.0, 0.0)},
                'confidence': 0.1,
                'method': 'pc_algorithm'
            }
    
    def discover_graph(self, data: pd.DataFrame) -> Dict[str, Any]:
        """
        Discover causal graph using PC algorithm.
        
        Args:
            data: Data for causal discovery
            
        Returns:
            Dictionary with discovered causal structure
        """
        logger.info("Discovering causal graph using PC algorithm")
        
        # Get numeric columns
        numeric_cols = [col for col in data.columns if data[col].dtype in ['int64', 'float64']]
        
        if len(numeric_cols) < 2:
            logger.warning("Need at least 2 numeric variables for PC algorithm")
            return {
                'nodes': [{'name': col} for col in numeric_cols],
                'edges': [],
                'method': 'pc_algorithm'
            }
        
        # Step 1: Build complete undirected graph
        graph = nx.Graph()
        for col in numeric_cols:
            graph.add_node(col)
        
        # Add all edges initially
        for i, var1 in enumerate(numeric_cols):
            for var2 in numeric_cols[i+1:]:
                graph.add_edge(var1, var2)
        
        # Step 2: Remove edges based on conditional independence
        # Test independence conditioning on increasing sets
        
        for order in range(self.max_conditioning_set_size + 1):
            edges_to_remove = []
            
            for edge in list(graph.edges()):
                var1, var2 = edge
                
                # Find conditioning sets
                neighbors1 = set(graph.neighbors(var1)) - {var2}
                neighbors2 = set(graph.neighbors(var2)) - {var1}
                conditioning_sets = neighbors1 | neighbors2
                
                # Test with all conditioning sets of current order
                independent = False
                
                if order == 0:
                    # Test marginal independence
                    independent = self._test_independence(data, var1, var2, [])
                else:
                    # Test conditional independence
                    for cond_set in combinations(conditioning_sets, min(order, len(conditioning_sets))):
                        independent = self._test_independence(data, var1, var2, list(cond_set))
                        if independent:
                            break
                
                if independent:
                    edges_to_remove.append(edge)
            
            # Remove independent edges
            for edge in edges_to_remove:
                graph.remove_edge(*edge)
        
        # Step 3: Orient edges (simplified - use correlation direction)
        edges = []
        for var1, var2 in graph.edges():
            # Determine direction based on correlation sign (simplified heuristic)
            corr = data[[var1, var2]].corr().iloc[0, 1]
            
            # Simple heuristic: variable with lower variance is likely cause
            var1_std = data[var1].std()
            var2_std = data[var2].std()
            
            if var1_std < var2_std:
                source, target = var1, var2
            else:
                source, target = var2, var1
            
            edges.append({
                'source': source,
                'target': target,
                'weight': abs(corr),
                'correlation': float(corr),
                'method': 'pc_algorithm'
            })
        
        logger.info(f"PC algorithm discovered {len(edges)} causal edges")
        
        return {
            'nodes': [{'name': node} for node in numeric_cols],
            'edges': edges,
            'method': 'pc_algorithm'
        }
    
    def _test_independence(
        self,
        data: pd.DataFrame,
        var1: str,
        var2: str,
        conditioning_set: List[str]
    ) -> bool:
        """
        Test conditional independence.
        
        Returns True if independent (edge should be removed).
        """
        try:
            if self.use_partial_correlation:
                # Use partial correlation
                if len(conditioning_set) == 0:
                    # Marginal independence
                    corr, p_value = pearsonr(data[var1], data[var2])
                else:
                    # Partial correlation
                    from scipy.stats import linregress
                    
                    # Residualize var1 and var2 on conditioning set
                    X = data[conditioning_set].values
                    
                    # Residualize var1
                    model1 = LinearRegression()
                    model1.fit(X, data[var1].values)
                    residuals1 = data[var1].values - model1.predict(X)
                    
                    # Residualize var2
                    model2 = LinearRegression()
                    model2.fit(X, data[var2].values)
                    residuals2 = data[var2].values - model2.predict(X)
                    
                    # Test correlation of residuals
                    corr, p_value = pearsonr(residuals1, residuals2)
            else:
                # Simple correlation test
                corr, p_value = pearsonr(data[var1], data[var2])
            
            # Independent if p-value > alpha
            return p_value > self.alpha
            
        except Exception as e:
            logger.debug(f"Error in independence test: {e}")
            return False  # Conservative: don't remove edge if test fails
    
    def _find_confounders_from_graph(
        self,
        graph: Dict[str, Any],
        treatment: str,
        outcome: str
    ) -> List[str]:
        """Find confounders from discovered graph."""
        edges = graph.get('edges', [])
        
        confounders = []
        
        # Find nodes that have paths to both treatment and outcome
        nodes = [edge['source'] for edge in edges] + [edge['target'] for edge in edges]
        unique_nodes = list(set(nodes))
        
        for node in unique_nodes:
            if node in [treatment, outcome]:
                continue
            
            # Check if node has edges to treatment and outcome
            has_path_to_treatment = any(
                edge['source'] == node and edge['target'] == treatment or
                edge['target'] == node and edge['source'] == treatment
                for edge in edges
            )
            
            has_path_to_outcome = any(
                edge['source'] == node and edge['target'] == outcome or
                edge['target'] == node and edge['source'] == outcome
                for edge in edges
            )
            
            if has_path_to_treatment and has_path_to_outcome:
                confounders.append(node)
        
        return confounders

