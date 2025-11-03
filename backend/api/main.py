"""Main FastAPI application."""
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import logging
from typing import Dict, Any

from backend.api.routes import anomalies, causal, actions, nl2sql, feedback, health
from backend.config.settings import settings
from backend.utils.exceptions import AyvloBaseException

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    logger.info("Starting Ayvlo backend services...")
    # Initialize services, connections, etc.
    yield
    # Shutdown
    logger.info("Shutting down Ayvlo backend services...")


# Create FastAPI app
app = FastAPI(
    title="Ayvlo API",
    description="Autonomous data intelligence platform",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # React/Vite dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router, tags=["Health"])
app.include_router(anomalies.router, prefix="/api/v1/anomalies", tags=["Anomaly Detection"])
app.include_router(causal.router, prefix="/api/v1/causal", tags=["Causal Inference"])
app.include_router(actions.router, prefix="/api/v1/actions", tags=["Autonomous Actions"])
app.include_router(nl2sql.router, prefix="/api/v1/nl2sql", tags=["NL2SQL"])
app.include_router(feedback.router, prefix="/api/v1/feedback", tags=["Learning & Feedback"])


@app.exception_handler(AyvloBaseException)
async def ayvlo_exception_handler(request: Request, exc: AyvloBaseException) -> JSONResponse:
    """
    Handle Ayvlo-specific exceptions.
    
    Maps exception types to appropriate HTTP status codes and formats
    error responses consistently across the API.
    
    Args:
        request: FastAPI request object
        exc: Ayvlo exception instance
        
    Returns:
        JSON response with error details and appropriate status code
    """
    from backend.utils.exceptions import EXCEPTION_STATUS_CODES
    
    # Determine status code based on exception type
    status_code = 500  # Default for unhandled exception types
    for exc_type, code in EXCEPTION_STATUS_CODES.items():
        if isinstance(exc, exc_type):
            status_code = code
            break
    
    logger.error(
        f"Ayvlo error: {exc.message}",
        extra={
            "error_code": exc.error_code,
            "status_code": status_code,
            "path": request.url.path,
            "details": exc.details
        }
    )
    
    return JSONResponse(
        status_code=status_code,
        content=exc.to_dict()
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Global exception handler for unexpected errors.
    
    Args:
        request: FastAPI request object
        exc: Exception instance
        
    Returns:
        JSON response with generic error message
    """
    logger.error(f"Unhandled exception: {exc}", exc_info=True, extra={"path": request.url.path})
    return JSONResponse(
        status_code=500,
        content={
            "error": "InternalServerError",
            "message": "An unexpected error occurred. Please contact support if this persists.",
            "details": {}
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

