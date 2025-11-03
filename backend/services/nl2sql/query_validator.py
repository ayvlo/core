"""Query Validator - Validates SQL queries."""
from typing import Dict, Any, Optional
import logging
import sqlparse
from sqlparse import sql
from sqlparse.tokens import Keyword, DML

logger = logging.getLogger(__name__)


class QueryValidator:
    """SQL Query Validator."""
    
    def __init__(self):
        """Initialize query validator."""
        # Allowed SQL keywords
        self.allowed_keywords = {
            'SELECT', 'FROM', 'WHERE', 'JOIN', 'INNER JOIN', 'LEFT JOIN',
            'RIGHT JOIN', 'GROUP BY', 'ORDER BY', 'HAVING', 'LIMIT',
            'COUNT', 'SUM', 'AVG', 'MAX', 'MIN', 'DISTINCT', 'AS'
        }
        
        # Forbidden keywords (prevent destructive operations)
        self.forbidden_keywords = {
            'DELETE', 'DROP', 'TRUNCATE', 'ALTER', 'CREATE', 'INSERT',
            'UPDATE', 'GRANT', 'REVOKE', 'EXEC', 'EXECUTE'
        }
        
        logger.info("Initialized QueryValidator")
    
    async def validate(self, sql_query: str) -> Dict[str, Any]:
        """
        Validate SQL query.
        
        Args:
            sql_query: SQL query string
            
        Returns:
            Dictionary with validation results:
                - valid: bool
                - error: Optional[str]
                - warnings: List[str]
        """
        errors = []
        warnings = []
        
        try:
            # Parse SQL
            parsed = sqlparse.parse(sql_query)
            
            if not parsed:
                return {
                    'valid': False,
                    'error': 'Invalid SQL syntax - could not parse query',
                    'warnings': []
                }
            
            # Check for forbidden keywords
            for statement in parsed:
                tokens = statement.flatten()
                for token in tokens:
                    if token.ttype in (Keyword, DML):
                        token_value = token.value.upper()
                        
                        if token_value in self.forbidden_keywords:
                            errors.append(
                                f"Forbidden operation: {token_value}. "
                                "Only SELECT queries are allowed."
                            )
            
            # Check for SQL injection patterns
            sql_lower = sql_query.lower()
            dangerous_patterns = [
                '; --', '; #', 'union select', 'or 1=1', 'or \'1\'=\'1\''
            ]
            
            for pattern in dangerous_patterns:
                if pattern in sql_lower:
                    errors.append(f"Potential SQL injection detected: {pattern}")
            
            # Check basic structure
            if 'select' not in sql_lower:
                errors.append("Query must be a SELECT statement")
            
            # Validate against schema (basic check)
            # In production, would validate against actual database schema
            schema_errors = self._validate_schema_references(sql_query)
            errors.extend(schema_errors)
            
            if errors:
                return {
                    'valid': False,
                    'error': '; '.join(errors),
                    'warnings': warnings
                }
            
            return {
                'valid': True,
                'error': None,
                'warnings': warnings
            }
        
        except Exception as e:
            logger.error(f"Error validating SQL: {e}")
            return {
                'valid': False,
                'error': f'Validation error: {str(e)}',
                'warnings': []
            }
    
    def _validate_schema_references(self, sql_query: str) -> list:
        """
        Validate table/column references (basic check).
        
        In production, this would validate against actual database schema.
        
        Args:
            sql_query: SQL query string
            
        Returns:
            List of validation errors
        """
        errors = []
        
        # Basic check for common table names
        # In production, this would query the actual database schema
        sql_lower = sql_query.lower()
        
        # Check for suspicious table/column names
        suspicious_patterns = [
            'information_schema',
            'pg_catalog',
            'sys.',
            'mysql.'
        ]
        
        for pattern in suspicious_patterns:
            if pattern in sql_lower:
                errors.append(f"Access to {pattern} is not allowed")
        
        return errors

