"""Tests for custom exception classes."""
import pytest
from backend.utils.exceptions import (
    AyvloBaseException,
    ValidationError,
    AnomalyDetectionError,
    NL2SQLError,
    EXCEPTION_STATUS_CODES
)


def test_ayvlo_base_exception():
    """Test base exception initialization and to_dict method."""
    exc = AyvloBaseException(
        message="Test error",
        error_code="TEST_ERROR",
        details={"key": "value"}
    )
    
    assert exc.message == "Test error"
    assert exc.error_code == "TEST_ERROR"
    assert exc.details == {"key": "value"}
    
    error_dict = exc.to_dict()
    assert error_dict["error"] == "TEST_ERROR"
    assert error_dict["message"] == "Test error"
    assert error_dict["details"] == {"key": "value"}


def test_ayvlo_base_exception_defaults():
    """Test base exception with default error code."""
    exc = AyvloBaseException(message="Test error")
    assert exc.error_code == "AyvloBaseException"
    assert exc.details == {}


def test_validation_error():
    """Test ValidationError exception."""
    exc = ValidationError(
        message="Invalid input",
        details={"field": "value"}
    )
    
    assert isinstance(exc, AyvloBaseException)
    assert exc.message == "Invalid input"
    assert exc.details == {"field": "value"}


def test_anomaly_detection_error():
    """Test AnomalyDetectionError exception."""
    exc = AnomalyDetectionError(
        message="Detection failed",
        error_code="DETECTION_FAILED"
    )
    
    assert isinstance(exc, AyvloBaseException)
    assert exc.message == "Detection failed"
    assert exc.error_code == "DETECTION_FAILED"


def test_nl2sql_error():
    """Test NL2SQLError exception."""
    exc = NL2SQLError(
        message="Query processing failed",
        details={"query": "SELECT * FROM users"}
    )
    
    assert isinstance(exc, AyvloBaseException)
    assert exc.message == "Query processing failed"


def test_exception_status_codes():
    """Test that all exceptions have status code mappings."""
    from backend.utils.exceptions import (
        ValidationError,
        AnomalyDetectionError,
        NL2SQLError,
        AuthenticationError,
        ResourceNotFoundError
    )
    
    assert ValidationError in EXCEPTION_STATUS_CODES
    assert AnomalyDetectionError in EXCEPTION_STATUS_CODES
    assert NL2SQLError in EXCEPTION_STATUS_CODES
    assert AuthenticationError in EXCEPTION_STATUS_CODES
    assert ResourceNotFoundError in EXCEPTION_STATUS_CODES
    
    # Verify status codes are valid HTTP status codes
    for status_code in EXCEPTION_STATUS_CODES.values():
        assert 400 <= status_code < 600, f"Invalid status code: {status_code}"

