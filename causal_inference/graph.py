"""Causal graph builder."""
from typing import Dict, List, Any, Optional
import logging
import pandas as pd
import networkx as nx

logger = logging.getLogger(__name__)


class CausalGraphBuilder:
    """Build and manage causal graphs."""
    
    def __init__(self):
        """Initialize causal graph builder."""
        self.graph = nx.DiGraph()
    
    def build_graph(
        self,
        data: pd.DataFrame,
        discovered_edges: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Build causal graph from discovered edges.
        
        Args:
            data: Data used for discovery
            discovered_edges: List of discovered edges from causal discovery
            
        Returns:
            Dictionary with graph structure
        """
        # Build NetworkX graph
        self.graph = nx.DiGraph()
        
        # Add nodes
        nodes = list(data.columns)
        for node in nodes:
            self.graph.add_node(node, name=node)
        
        # Add edges
        for edge in discovered_edges:
            source = edge.get('source')
            target = edge.get('target')
            
            if source and target and source in nodes and target in nodes:
                self.graph.add_edge(
                    source,
                    target,
                    weight=edge.get('weight', 1.0),
                    method=edge.get('method', 'unknown'),
                    correlation=edge.get('correlation', 0.0)
                )
        
        # Build graph structure dictionary
        graph_structure = {
            'nodes': [
                {
                    'name': node,
                    'type': 'variable',
                    'in_degree': self.graph.in_degree(node),
                    'out_degree': self.graph.out_degree(node)
                }
                for node in self.graph.nodes()
            ],
            'edges': [
                {
                    'source': source,
                    'target': target,
                    'weight': self.graph[source][target].get('weight', 1.0),
                    'method': self.graph[source][target].get('method', 'unknown'),
                    'correlation': self.graph[source][target].get('correlation', 0.0)
                }
                for source, target in self.graph.edges()
            ],
            'n_nodes': self.graph.number_of_nodes(),
            'n_edges': self.graph.number_of_edges()
        }
        
        logger.info(
            f"Built causal graph with {graph_structure['n_nodes']} nodes "
            f"and {graph_structure['n_edges']} edges"
        )
        
        return graph_structure
    
    def find_paths(
        self,
        source: str,
        target: str,
        max_length: int = 5
    ) -> List[List[str]]:
        """
        Find all paths from source to target in causal graph.
        
        Args:
            source: Source node
            target: Target node
            max_length: Maximum path length
            
        Returns:
            List of paths (each path is a list of node names)
        """
        if source not in self.graph or target not in self.graph:
            return []
        
        try:
            paths = list(nx.all_simple_paths(
                self.graph,
                source,
                target,
                cutoff=max_length
            ))
            return paths
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return []
    
    def get_ancestors(self, node: str) -> List[str]:
        """Get all ancestors (causes) of a node."""
        if node not in self.graph:
            return []
        
        try:
            ancestors = list(nx.ancestors(self.graph, node))
            return ancestors
        except nx.NodeNotFound:
            return []
    
    def get_descendants(self, node: str) -> List[str]:
        """Get all descendants (effects) of a node."""
        if node not in self.graph:
            return []
        
        try:
            descendants = list(nx.descendants(self.graph, node))
            return descendants
        except nx.NodeNotFound:
            return []

