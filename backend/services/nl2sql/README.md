# Natural Language to SQL (NL2SQL)

**Let non-technical users query data conversationally.**

This system converts natural language queries into SQL, executes them, and explains results in plain English.

## Features

✅ **Schema-Aware SQL Generation** - Uses vector embeddings to find relevant tables/columns  
✅ **Query Validation** - Validates SQL before execution to prevent errors  
✅ **Query Optimization** - Optimizes queries using EXPLAIN ANALYZE  
✅ **Result Caching** - Redis-based caching for faster repeated queries  
✅ **Hallucination Prevention** - Schema grounding ensures only real tables are used  
✅ **Natural Language Explanations** - Explains results in conversational language  
✅ **Multi-LLM Support** - OpenAI GPT-4, Anthropic Claude, or Llama2  

## Architecture

```
Natural Language Query
    ↓
Intent & Entity Extraction
    ↓
Schema Mapping (Vector Search)
    ↓
SQL Generation (LLM)
    ↓
Query Validation
    ↓
Query Optimization
    ↓
Query Execution
    ↓
Result Explanation
    ↓
Cached Result
```

## Quick Start

### Basic Usage

```python
from nl2sql.engine import NL2SQLEngine

# Initialize engine
engine = NL2SQLEngine(
    llm_provider="openai",  # or "anthropic", "llama"
    enable_cache=True,
    enable_optimization=True
)

# Process natural language query
result = await engine.process_query(
    "Show me the top 10 customers by revenue"
)

print(f"SQL: {result.sql}")
print(f"Results: {result.results}")
print(f"Explanation: {result.explanation}")
```

### Configuration

Set environment variables:

```bash
# LLM API Keys
export OPENAI_API_KEY="your_key"
export ANTHROPIC_API_KEY="your_key"

# Vector Database
export PINECONE_API_KEY="your_key"
export PINECONE_ENVIRONMENT="us-east-1"
export PINECONE_INDEX_NAME="nl2sql-schema"

# Redis Cache
export REDIS_HOST="localhost"
export REDIS_PORT=6379
```

## Components

### 1. NL2SQLEngine

Main engine orchestrating the NL2SQL pipeline.

```python
engine = NL2SQLEngine(
    llm_provider="openai",
    model_name="gpt-4-turbo-preview",
    enable_cache=True,
    enable_optimization=True,
    vector_db_type="pinecone"
)
```

### 2. LLMIntegration

Multi-provider LLM integration.

**Supported Providers:**
- **OpenAI** - GPT-4, GPT-3.5-turbo
- **Anthropic** - Claude 3 Opus, Sonnet
- **Llama** - Local Llama2 models

```python
from nl2sql.llm_integration import LLMIntegration

llm = LLMIntegration(provider="openai", model_name="gpt-4-turbo-preview")
response = await llm.generate("Your prompt here")
```

### 3. SchemaMapper

Schema mapping with vector embeddings.

Uses vector database (Pinecone/Weaviate) to find relevant tables/columns for queries.

**Key Features:**
- Vector embeddings of schema metadata
- Semantic search for relevant tables
- Prevents hallucination by grounding in actual schema

```python
from nl2sql.schema_mapper import SchemaMapper

mapper = SchemaMapper(vector_db_type="pinecone")
relevant_schema = await mapper.get_relevant_tables(
    entities=["customers", "orders"],
    intent="SELECT"
)
```

### 4. QueryValidator

SQL query validation.

**Validations:**
- Syntax validation
- Forbidden operation detection (DELETE, DROP, etc.)
- SQL injection prevention
- Schema reference validation

```python
from nl2sql.query_validator import QueryValidator

validator = QueryValidator()
result = await validator.validate(sql_query)

if result['valid']:
    print("Query is valid!")
else:
    print(f"Error: {result['error']}")
```

### 5. QueryOptimizer

Query optimization using EXPLAIN ANALYZE.

**Optimizations:**
- Adds LIMIT clauses for safety
- Suggests index usage
- Optimizes JOIN order
- Removes unnecessary DISTINCT

```python
from nl2sql.query_optimizer import QueryOptimizer

optimizer = QueryOptimizer()
optimized_sql = await optimizer.optimize(sql_query)
```

### 6. ResultExplainer

Natural language explanations of query results.

```python
from nl2sql.result_explainer import ResultExplainer

explainer = ResultExplainer(llm=llm)
explanation = await explainer.explain(
    results=results,
    natural_language_query="Show me top customers",
    sql=sql_query
)
```

### 7. ResultCache

Redis-based result caching.

```python
from nl2sql.cache import ResultCache

cache = ResultCache(
    redis_host="localhost",
    redis_port=6379,
    ttl_seconds=3600  # 1 hour
)

# Get cached result
cached = await cache.get(query)

# Cache result
await cache.set(query, result)
```

## Examples

### Example 1: Simple Query

```python
result = await engine.process_query(
    "How many customers do we have?"
)

# Output:
# SQL: SELECT COUNT(*) FROM customers;
# Explanation: You have 1,234 customers in total.
```

### Example 2: Complex Query

```python
result = await engine.process_query(
    "What is the average order value for customers "
    "who made purchases in the last 30 days?"
)

# Output:
# SQL: SELECT AVG(amount) FROM orders 
#      WHERE created_at >= CURRENT_DATE - INTERVAL '30 days';
# Explanation: The average order value for recent customers is $125.50.
```

### Example 3: Cached Query

```python
# First query (cache miss)
result1 = await engine.process_query("Show me total sales")
# Execution time: 2.5s

# Second query (cache hit)
result2 = await engine.process_query("Show me total sales")
# Execution time: 0.01s (200x faster!)
```

## Schema Grounding

Schema grounding prevents LLM hallucination by:

1. **Vector Search** - Finds relevant tables using semantic search
2. **Schema Validation** - Only uses tables/columns from actual schema
3. **Entity Mapping** - Maps natural language entities to database entities

```python
# Query mentions "users" table, but actual table is "customers"
query = "Show me data from the users table"

# Schema grounding maps to actual schema:
# SQL uses "customers" table (actual table), not "users"
result = await engine.process_query(query)
```

## Query Optimization

Query optimization improves performance:

- **LIMIT Addition** - Adds LIMIT for safety (prevents runaway queries)
- **Index Suggestions** - Suggests indexes based on WHERE clauses
- **JOIN Optimization** - Optimizes JOIN order for better performance

## Caching Strategy

Results are cached based on:

- **Query Hash** - MD5 hash of normalized query
- **TTL** - Time-to-live (default: 1 hour)
- **Automatic Invalidation** - Cache expires automatically

```python
# Enable/disable caching
engine = NL2SQLEngine(enable_cache=True)

# Clear cache
await engine.cache.clear()
```

## Security

### SQL Injection Prevention

- Query validation checks for injection patterns
- Schema grounding prevents access to system tables
- Only SELECT queries are allowed

### Access Control

- Validate queries against user permissions
- Restrict access to sensitive tables
- Rate limiting for queries

## Performance

- **Caching**: Up to 200x faster for repeated queries
- **Optimization**: 10-50% query performance improvement
- **Vector Search**: <100ms for schema lookup

## Best Practices

1. **Index Schema** - Index database schema for fast vector search
2. **Cache Aggressively** - Cache common queries
3. **Validate Always** - Always validate SQL before execution
4. **Monitor Queries** - Log all queries for analysis
5. **Rate Limiting** - Limit queries per user to prevent abuse

## Limitations

- Requires LLM API access (OpenAI/Anthropic)
- Vector database needed for schema search
- SQL generation accuracy depends on schema quality
- Complex queries may require refinement

## License

MIT

