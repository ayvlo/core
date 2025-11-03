"""Natural Language to SQL Engine."""
from typing import Dict, List, Any, Optional, Tuple
import logging
import asyncio
from dataclasses import dataclass
from datetime import datetime

from backend.services.nl2sql.schema_mapper import SchemaMapper
from backend.services.nl2sql.query_validator import QueryValidator
from backend.services.nl2sql.result_explainer import ResultExplainer
from backend.services.nl2sql.llm_integration import LLMIntegration
from backend.services.nl2sql.query_optimizer import QueryOptimizer
from backend.services.nl2sql.cache import ResultCache

logger = logging.getLogger(__name__)


@dataclass
class NL2SQLResult:
    """Result from NL2SQL query."""
    results: List[Dict[str, Any]]
    sql: str
    explanation: str
    execution_time: float
    cached: bool = False
    optimized: bool = False
    confidence: float = 0.0
    intent: Optional[str] = None
    entities: Optional[List[str]] = None


class NL2SQLEngine:
    """
    Natural Language to SQL Engine.
    
    Allows non-technical users to query data conversationally.
    
    Features:
    - Schema-aware SQL generation
    - Query validation and optimization
    - Result explanation in natural language
    - Caching for performance
    - Hallucination prevention through schema grounding
    """
    
    def __init__(
        self,
        llm_provider: str = "openai",  # openai, anthropic, llama
        model_name: Optional[str] = None,
        enable_cache: bool = True,
        enable_optimization: bool = True,
        vector_db_type: str = "pinecone"  # pinecone, weaviate
    ):
        """
        Initialize NL2SQL engine.
        
        Args:
            llm_provider: LLM provider (openai, anthropic, llama)
            model_name: Specific model name (defaults to provider defaults)
            enable_cache: Enable result caching
            enable_optimization: Enable query optimization
            vector_db_type: Vector database type (pinecone, weaviate)
        """
        # LLM integration
        self.llm = LLMIntegration(provider=llm_provider, model_name=model_name)
        
        # Schema mapper with vector embeddings
        self.schema_mapper = SchemaMapper(vector_db_type=vector_db_type)
        
        # Query validator
        self.query_validator = QueryValidator()
        
        # Result explainer
        self.result_explainer = ResultExplainer(llm=self.llm)
        
        # Query optimizer
        self.query_optimizer = QueryOptimizer() if enable_optimization else None
        
        # Result cache
        self.cache = ResultCache() if enable_cache else None
        
        # Configuration
        self.enable_cache = enable_cache
        self.enable_optimization = enable_optimization
        
        logger.info(f"Initialized NL2SQLEngine with {llm_provider} LLM")
    
    async def process_query(
        self,
        natural_language_query: str,
        user_context: Optional[Dict[str, Any]] = None,
        database: Optional[str] = None
    ) -> NL2SQLResult:
        """
        Process natural language query and return SQL results.
        
        Args:
            natural_language_query: Natural language query string
            user_context: Optional user context (preferences, history)
            database: Optional database name (defaults to configured database)
            
        Returns:
            NL2SQLResult with results, SQL, and explanation
        """
        start_time = datetime.utcnow()
        
        logger.info(f"Processing NL query: {natural_language_query[:100]}...")
        
        # Check cache first
        if self.enable_cache and self.cache:
            cached_result = await self.cache.get(natural_language_query)
            if cached_result:
                logger.info("Returning cached result")
                cached_result.cached = True
                return cached_result
        
        # Extract intent and entities
        intent = await self.extract_intent(natural_language_query)
        entities = await self.extract_entities(natural_language_query)
        
        logger.info(f"Intent: {intent}, Entities: {entities}")
        
        # Get relevant schema using vector search
        relevant_schema = await self.schema_mapper.get_relevant_tables(
            entities=entities,
            intent=intent
        )
        
        logger.info(f"Found {len(relevant_schema.get('tables', []))} relevant tables")
        
        # Generate SQL with schema awareness
        sql = await self.generate_sql(
            intent=intent,
            entities=entities,
            schema=relevant_schema,
            natural_language_query=natural_language_query
        )
        
        logger.info(f"Generated SQL: {sql[:200]}...")
        
        # Validate SQL
        validation_result = await self.query_validator.validate(sql)
        
        if not validation_result['valid']:
            logger.error(f"SQL validation failed: {validation_result.get('error')}")
            return NL2SQLResult(
                results=[],
                sql=sql,
                explanation=f"Query validation failed: {validation_result.get('error')}",
                execution_time=(datetime.utcnow() - start_time).total_seconds(),
                confidence=0.0,
                intent=intent,
                entities=entities
            )
        
        # Optimize query if enabled
        optimized_sql = sql
        if self.enable_optimization and self.query_optimizer:
            optimized_sql = await self.query_optimizer.optimize(sql)
            logger.info("Query optimized")
        
        # Execute query
        try:
            results = await self.execute_query(optimized_sql, database=database)
            
            # Generate explanation
            explanation = await self.result_explainer.explain(
                results=results,
                natural_language_query=natural_language_query,
                sql=optimized_sql
            )
            
            execution_time = (datetime.utcnow() - start_time).total_seconds()
            
            # Calculate confidence based on validation and results
            confidence = self._calculate_confidence(
                validation_result,
                results,
                relevant_schema
            )
            
            result = NL2SQLResult(
                results=results,
                sql=optimized_sql,
                explanation=explanation,
                execution_time=execution_time,
                optimized=(optimized_sql != sql),
                confidence=confidence,
                intent=intent,
                entities=entities
            )
            
            # Cache result
            if self.enable_cache and self.cache:
                await self.cache.set(natural_language_query, result)
            
            return result
        
        except Exception as e:
            logger.error(f"Error executing query: {e}", exc_info=True)
            return NL2SQLResult(
                results=[],
                sql=optimized_sql,
                explanation=f"Error executing query: {str(e)}",
                execution_time=(datetime.utcnow() - start_time).total_seconds(),
                confidence=0.0,
                intent=intent,
                entities=entities
            )
    
    async def extract_intent(self, query: str) -> str:
        """
        Extract intent from natural language query.
        
        Args:
            query: Natural language query
            
        Returns:
            Intent string (e.g., 'SELECT', 'AGGREGATE', 'COMPARE')
        """
        intent_prompt = f"""
        Analyze this natural language query and determine the intent.
        
        Query: {query}
        
        Intent should be one of:
        - SELECT: Simple data retrieval
        - AGGREGATE: Count, sum, average, etc.
        - COMPARE: Comparison between entities
        - TREND: Time series analysis
        - FILTER: Filtered retrieval
        
        Return only the intent keyword:
        """
        
        intent = await self.llm.generate(intent_prompt)
        intent = intent.strip().upper()
        
        # Validate intent
        valid_intents = ['SELECT', 'AGGREGATE', 'COMPARE', 'TREND', 'FILTER']
        if intent not in valid_intents:
            # Default to SELECT
            intent = 'SELECT'
        
        return intent
    
    async def extract_entities(self, query: str) -> List[str]:
        """
        Extract entities (table/column names) from natural language query.
        
        Args:
            query: Natural language query
            
        Returns:
            List of entity names
        """
        entity_prompt = f"""
        Extract relevant database entities (table names, column names) from this query.
        
        Query: {query}
        
        Return a comma-separated list of entities mentioned in the query.
        Focus on actual data entities (e.g., "customers", "orders", "sales", "revenue").
        
        Entities:
        """
        
        entities_text = await self.llm.generate(entity_prompt)
        entities = [e.strip() for e in entities_text.split(',') if e.strip()]
        
        return entities
    
    async def generate_sql(
        self,
        intent: str,
        entities: List[str],
        schema: Dict[str, Any],
        natural_language_query: str
    ) -> str:
        """
        Generate SQL query from intent, entities, and schema.
        
        Args:
            intent: Query intent
            entities: Extracted entities
            schema: Relevant database schema
            
        Returns:
            SQL query string
        """
        # Build schema context
        schema_context = self._build_schema_context(schema)
        
        sql_prompt = f"""
        Generate a SQL query based on the following:
        
        Natural Language Query: {natural_language_query}
        Intent: {intent}
        Entities: {', '.join(entities)}
        
        Database Schema:
        {schema_context}
        
        Requirements:
        1. Generate valid SQL that matches the natural language query
        2. Use only tables and columns from the provided schema (hallucination prevention)
        3. Include appropriate WHERE clauses, JOINs, and aggregations
        4. Return only the SQL query, no explanations
        
        SQL Query:
        """
        
        sql = await self.llm.generate(sql_prompt)
        
        # Clean SQL (remove markdown code blocks if present)
        sql = sql.strip()
        if sql.startswith('```sql'):
            sql = sql[6:]
        if sql.startswith('```'):
            sql = sql[3:]
        if sql.endswith('```'):
            sql = sql[:-3]
        sql = sql.strip()
        
        return sql
    
    def _build_schema_context(self, schema: Dict[str, Any]) -> str:
        """Build schema context string for LLM."""
        context_parts = []
        
        tables = schema.get('tables', [])
        for table in tables:
            table_name = table.get('name', '')
            columns = table.get('columns', [])
            
            context_parts.append(f"Table: {table_name}")
            for col in columns:
                col_name = col.get('name', '')
                col_type = col.get('type', '')
                context_parts.append(f"  - {col_name} ({col_type})")
        
        return '\n'.join(context_parts)
    
    async def execute_query(
        self,
        sql: str,
        database: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Execute SQL query.
        
        Args:
            sql: SQL query string
            database: Database name (optional)
            
        Returns:
            List of result rows as dictionaries
        """
        try:
            from backend.config.settings import settings as app_settings
            import psycopg2
            from psycopg2.extras import RealDictCursor
            
            # Connect to database
            conn = psycopg2.connect(
                host=app_settings.source_db_host,
                port=app_settings.source_db_port,
                database=database or app_settings.source_db_name,
                user=app_settings.source_db_user,
                password=app_settings.source_db_password
            )
            
            # Execute query with DictCursor for column names
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute(sql)
            
            # Fetch results
            rows = cursor.fetchall()
            
            # Convert to list of dictionaries
            results = [dict(row) for row in rows]
            
            # Close connection
            cursor.close()
            conn.close()
            
            logger.info(f"Executed query, returned {len(results)} rows")
            
            return results
        
        except ImportError:
            logger.warning("psycopg2 not available - using mock database execution")
            return []
        
        except Exception as e:
            logger.error(f"Error executing SQL query: {e}")
            raise
    
    def _calculate_confidence(
        self,
        validation_result: Dict[str, Any],
        results: List[Dict[str, Any]],
        schema: Dict[str, Any]
    ) -> float:
        """
        Calculate confidence score for the query.
        
        Args:
            validation_result: Query validation result
            results: Query results
            schema: Used schema
            
        Returns:
            Confidence score (0.0 to 1.0)
        """
        confidence = 0.5  # Base confidence
        
        # Boost confidence if validation passed
        if validation_result.get('valid', False):
            confidence += 0.3
        
        # Boost confidence if results returned
        if results:
            confidence += 0.1
        
        # Boost confidence if schema is well-matched
        if schema.get('tables'):
            confidence += 0.1
        
        return min(1.0, confidence)

