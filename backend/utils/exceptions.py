"""Custom exception classes for better error handling and clarity."""
from typing import Optional, Dict, Any


class AyvloBaseException(Exception):
    """Base exception for all Ayvlo-specific errors."""
    
    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize base exception.
        
        Args:
            message: Human-readable error message
            error_code: Unique error code for error handling
            details: Additional error details for debugging
        """
        super().__init__(message)
        self.message = message
        self.error_code = error_code or self.__class__.__name__
        self.details = details or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert exception to dictionary for API responses."""
        return {
            "error": self.error_code,
            "message": self.message,
            "details": self.details
        }


class ValidationError(AyvloBaseException):
    """Raised when input validation fails."""
    pass


class ConfigurationError(AyvloBaseException):
    """Raised when configuration is invalid or missing."""
    pass


class DatabaseError(AyvloBaseException):
    """Raised when database operations fail."""
    pass


class DatabaseConnectionError(DatabaseError):
    """Raised when database connection fails."""
    pass


class QueryExecutionError(DatabaseError):
    """Raised when SQL query execution fails."""
    pass


class ExternalServiceError(AyvloBaseException):
    """Raised when external service calls fail."""
    pass


class LLMServiceError(ExternalServiceError):
    """Raised when LLM service calls fail."""
    pass


class StripeAPIError(ExternalServiceError):
    """Raised when Stripe API calls fail."""
    pass


class SlackAPIError(ExternalServiceError):
    """Raised when Slack API calls fail."""
    pass


class AnomalyDetectionError(AyvloBaseException):
    """Raised when anomaly detection fails."""
    pass


class CausalInferenceError(AyvloBaseException):
    """Raised when causal inference fails."""
    pass


class NL2SQLError(AyvloBaseException):
    """Raised when NL2SQL processing fails."""
    pass


class SchemaMappingError(NL2SQLError):
    """Raised when schema mapping fails."""
    pass


class QueryValidationError(NL2SQLError):
    """Raised when query validation fails."""
    pass


class ActionExecutionError(AyvloBaseException):
    """Raised when autonomous action execution fails."""
    pass


class AuthenticationError(AyvloBaseException):
    """Raised when authentication fails."""
    pass


class AuthorizationError(AyvloBaseException):
    """Raised when authorization fails."""
    pass


class RateLimitError(AyvloBaseException):
    """Raised when rate limit is exceeded."""
    pass


class ResourceNotFoundError(AyvloBaseException):
    """Raised when a requested resource is not found."""
    pass


# HTTP status code mappings for exceptions
EXCEPTION_STATUS_CODES = {
    ValidationError: 400,
    ConfigurationError: 500,
    DatabaseConnectionError: 503,
    QueryExecutionError: 500,
    ExternalServiceError: 502,
    LLMServiceError: 502,
    StripeAPIError: 502,
    SlackAPIError: 502,
    AnomalyDetectionError: 500,
    CausalInferenceError: 500,
    NL2SQLError: 500,
    SchemaMappingError: 500,
    QueryValidationError: 400,
    ActionExecutionError: 500,
    AuthenticationError: 401,
    AuthorizationError: 403,
    RateLimitError: 429,
    ResourceNotFoundError: 404,
}

