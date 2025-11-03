"""Example usage of NL2SQL engine."""
import logging
import asyncio

from nl2sql.engine import NL2SQLEngine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def example_basic_query():
    """Example: Basic NL2SQL query."""
    logger.info("=" * 60)
    logger.info("Example 1: Basic NL2SQL Query")
    logger.info("=" * 60)
    
    # Initialize engine
    engine = NL2SQLEngine(
        llm_provider="openai",  # or "anthropic", "llama"
        enable_cache=True,
        enable_optimization=True
    )
    
    # Process natural language query
    query = "Show me the top 10 customers by revenue"
    
    logger.info(f"\nNatural Language Query: {query}")
    
    result = await engine.process_query(query)
    
    logger.info(f"\nGenerated SQL:\n{result.sql}")
    logger.info(f"\nExplanation: {result.explanation}")
    logger.info(f"\nConfidence: {result.confidence:.2%}")
    logger.info(f"\nExecution Time: {result.execution_time:.3f}s")
    logger.info(f"\nCached: {result.cached}")
    logger.info(f"\nOptimized: {result.optimized}")
    logger.info(f"\nIntent: {result.intent}")
    logger.info(f"\nEntities: {result.entities}")


async def example_complex_query():
    """Example: Complex NL2SQL query."""
    logger.info("=" * 60)
    logger.info("Example 2: Complex NL2SQL Query")
    logger.info("=" * 60)
    
    engine = NL2SQLEngine(enable_cache=True)
    
    query = "What is the average order value for customers who made purchases in the last 30 days?"
    
    logger.info(f"\nNatural Language Query: {query}")
    
    result = await engine.process_query(query)
    
    logger.info(f"\nGenerated SQL:\n{result.sql}")
    logger.info(f"\nExplanation: {result.explanation}")
    logger.info(f"\nResults: {len(result.results)} rows")


async def example_cached_query():
    """Example: Cached query (faster response)."""
    logger.info("=" * 60)
    logger.info("Example 3: Cached Query")
    logger.info("=" * 60)
    
    engine = NL2SQLEngine(enable_cache=True)
    
    query = "Show me total sales by month"
    
    # First query (cache miss)
    logger.info("\nFirst query (cache miss):")
    start = asyncio.get_event_loop().time()
    result1 = await engine.process_query(query)
    time1 = asyncio.get_event_loop().time() - start
    
    logger.info(f"Execution time: {time1:.3f}s")
    logger.info(f"Cached: {result1.cached}")
    
    # Second query (cache hit)
    logger.info("\nSecond query (cache hit):")
    start = asyncio.get_event_loop().time()
    result2 = await engine.process_query(query)
    time2 = asyncio.get_event_loop().time() - start
    
    logger.info(f"Execution time: {time2:.3f}s")
    logger.info(f"Cached: {result2.cached}")
    logger.info(f"Speed improvement: {time1/time2:.1f}x faster")


async def example_schema_grounding():
    """Example: Schema grounding prevents hallucination."""
    logger.info("=" * 60)
    logger.info("Example 4: Schema Grounding")
    logger.info("=" * 60)
    
    engine = NL2SQLEngine(enable_cache=False)
    
    # Query that might hallucinate tables
    query = "Show me customer data from the users table"
    
    logger.info(f"\nNatural Language Query: {query}")
    logger.info("\nNote: If 'users' table doesn't exist, schema grounding")
    logger.info("will map to actual table (e.g., 'customers')")
    
    result = await engine.process_query(query)
    
    logger.info(f"\nGenerated SQL:\n{result.sql}")
    logger.info(f"\nEntities found: {result.entities}")
    logger.info("\nSchema grounding ensures only real tables are used")


async def main():
    """Run all examples."""
    await example_basic_query()
    print("\n")
    
    await example_complex_query()
    print("\n")
    
    await example_cached_query()
    print("\n")
    
    await example_schema_grounding()


if __name__ == "__main__":
    asyncio.run(main())

