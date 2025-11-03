"""Result Explainer - Explains query results in natural language."""
from typing import List, Dict, Any
import logging

from backend.services.nl2sql.llm_integration import LLMIntegration

logger = logging.getLogger(__name__)


class ResultExplainer:
    """Explains query results in natural language."""
    
    def __init__(self, llm: LLMIntegration):
        """
        Initialize result explainer.
        
        Args:
            llm: LLM integration for generating explanations
        """
        self.llm = llm
        logger.info("Initialized ResultExplainer")
    
    async def explain(
        self,
        results: List[Dict[str, Any]],
        natural_language_query: str,
        sql: str
    ) -> str:
        """
        Explain query results in natural language.
        
        Args:
            results: Query results
            natural_language_query: Original natural language query
            sql: Generated SQL query
            
        Returns:
            Natural language explanation of results
        """
        try:
            # Build results summary
            num_results = len(results)
            
            if num_results == 0:
                return "No results found for your query."
            
            # Sample first few rows for explanation
            sample_rows = results[:5]
            
            # Get column names
            if sample_rows:
                columns = list(sample_rows[0].keys())
            else:
                columns = []
            
            # Build explanation prompt
            explanation_prompt = f"""
            Explain these database query results in natural language.
            
            Original Question: {natural_language_query}
            
            Query Results:
            Number of rows: {num_results}
            Columns: {', '.join(columns)}
            
            Sample results:
            {self._format_results(sample_rows)}
            
            Provide a clear, conversational explanation of what these results mean.
            Keep it concise (2-3 sentences).
            
            Explanation:
            """
            
            explanation = await self.llm.generate(explanation_prompt, max_tokens=200)
            
            return explanation.strip()
        
        except Exception as e:
            logger.error(f"Error explaining results: {e}")
            return f"Found {len(results)} results. (Could not generate detailed explanation: {str(e)})"
    
    def _format_results(self, results: List[Dict[str, Any]]) -> str:
        """Format results for LLM prompt."""
        if not results:
            return "No results"
        
        formatted = []
        for i, row in enumerate(results, 1):
            row_str = ', '.join([f"{k}: {v}" for k, v in row.items()])
            formatted.append(f"Row {i}: {row_str}")
        
        return '\n'.join(formatted)

