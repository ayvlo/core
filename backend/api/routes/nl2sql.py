"""NL2SQL API endpoints."""
from fastapi import APIRouter, HTTPException
from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field
import logging

from backend.services.nl2sql.engine import NL2SQLEngine, NL2SQLResult
from backend.utils.exceptions import (
    NL2SQLError,
    SchemaMappingError,
    QueryValidationError,
    ValidationError
)

logger = logging.getLogger(__name__)
router = APIRouter()


class NL2SQLRequest(BaseModel):
    """Request for NL2SQL query."""
    query: str = Field(..., min_length=1, description="Natural language query to convert to SQL")
    user_context: Optional[Dict[str, Any]] = Field(None, description="Optional user context for personalization")
    database: Optional[str] = Field(None, description="Target database name")


class NL2SQLResponse(BaseModel):
    """Response from NL2SQL query."""
    results: List[Dict[str, Any]] = Field(..., description="Query results")
    sql: str = Field(..., description="Generated SQL query")
    explanation: str = Field(..., description="Natural language explanation of the query")
    execution_time: float = Field(..., description="Query execution time in seconds")
    cached: bool = Field(..., description="Whether results were served from cache")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score (0-1)")
    intent: Optional[str] = Field(None, description="Detected query intent")
    entities: Optional[List[str]] = Field(None, description="Detected entities in the query")


@router.post("/query", response_model=NL2SQLResponse)
async def process_nl_query(request: NL2SQLRequest) -> NL2SQLResponse:
    """
    Process natural language query and convert it to SQL.
    
    This endpoint accepts a natural language query, converts it to SQL,
    executes it, and returns results with an explanation.
    
    Args:
        request: NL2SQL request containing the natural language query
        
    Returns:
        NL2SQLResponse containing query results, SQL, and explanation
        
    Raises:
        ValidationError: If the query is invalid or empty
        SchemaMappingError: If schema mapping fails
        QueryValidationError: If generated SQL is invalid
        NL2SQLError: For other NL2SQL processing errors
    """
    try:
        # Validate request
        if not request.query or not request.query.strip():
            raise ValidationError(
                message="Query cannot be empty",
                error_code="EMPTY_QUERY",
                details={"query": request.query}
            )
        
        # Initialize engine
        engine = NL2SQLEngine(
            llm_provider="openai",
            enable_cache=True,
            enable_optimization=True
        )
        
        # Process query
        result = await engine.process_query(
            natural_language_query=request.query,
            user_context=request.user_context,
            database=request.database
        )
        
        logger.info(
            f"Successfully processed NL2SQL query",
            extra={
                "query_length": len(request.query),
                "cached": result.cached,
                "confidence": result.confidence
            }
        )
        
        return NL2SQLResponse(
            results=result.results,
            sql=result.sql,
            explanation=result.explanation,
            execution_time=result.execution_time,
            cached=result.cached,
            confidence=result.confidence,
            intent=result.intent,
            entities=result.entities
        )
    
    except ValidationError:
        raise
    except SchemaMappingError as e:
        raise NL2SQLError(
            message=f"Schema mapping failed: {e.message}",
            error_code="SCHEMA_MAPPING_ERROR",
            details=e.details
        )
    except QueryValidationError as e:
        raise NL2SQLError(
            message=f"Query validation failed: {e.message}",
            error_code="QUERY_VALIDATION_ERROR",
            details=e.details
        )
    except NL2SQLError:
        raise
    except Exception as e:
        logger.exception(f"Unexpected error in NL2SQL query processing: {e}")
        raise NL2SQLError(
            message="An unexpected error occurred while processing your query",
            error_code="UNEXPECTED_ERROR",
            details={"original_error": str(e)}
        )


@router.post("/index-schema")
async def index_schema(schema: Dict[str, Any]) -> Dict[str, str]:
    """
    Index database schema for NL2SQL processing.
    
    This endpoint indexes the database schema to enable accurate
    SQL generation from natural language queries.
    
    Args:
        schema: Database schema definition (tables, columns, types, relationships)
        
    Returns:
        Success status message
        
    Raises:
        ValidationError: If schema is invalid or missing required fields
        SchemaMappingError: If schema indexing fails
    """
    try:
        # Validate schema
        if not schema:
            raise ValidationError(
                message="Schema cannot be empty",
                error_code="EMPTY_SCHEMA",
                details={}
            )
        
        if "tables" not in schema and not isinstance(schema.get("tables"), list):
            raise ValidationError(
                message="Schema must contain a 'tables' field with a list of table definitions",
                error_code="INVALID_SCHEMA_FORMAT",
                details={"schema_keys": list(schema.keys())}
            )
        
        engine = NL2SQLEngine()
        await engine.schema_mapper.index_schema(schema)
        
        logger.info(
            "Schema indexed successfully",
            extra={"tables_count": len(schema.get("tables", []))}
        )
        
        return {
            "status": "schema_indexed",
            "message": "Schema indexed successfully",
            "tables_count": len(schema.get("tables", []))
        }
    
    except ValidationError:
        raise
    except SchemaMappingError as e:
        raise NL2SQLError(
            message=f"Schema indexing failed: {e.message}",
            error_code="SCHEMA_INDEXING_ERROR",
            details=e.details
        )
    except Exception as e:
        logger.exception(f"Unexpected error in schema indexing: {e}")
        raise NL2SQLError(
            message="An unexpected error occurred while indexing the schema",
            error_code="SCHEMA_INDEXING_UNEXPECTED_ERROR",
            details={"original_error": str(e)}
        )

