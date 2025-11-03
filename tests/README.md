# Test Suite

Comprehensive test suite for the Ayvlo platform following production-grade testing practices.

## Test Structure

```
tests/
├── __init__.py           # Test package initialization
├── conftest.py           # Shared fixtures and test configuration
├── test_exceptions.py    # Tests for custom exception classes
├── test_api_anomalies.py # Tests for anomaly detection API
└── README.md            # This file
```

## Running Tests

### Run all tests
```bash
pytest
```

### Run with coverage
```bash
pytest --cov=backend --cov-report=html
```

### Run specific test file
```bash
pytest tests/test_api_anomalies.py
```

### Run with markers
```bash
pytest -m unit          # Run only unit tests
pytest -m integration   # Run only integration tests
pytest -m slow          # Run slow tests
```

## Test Categories

Tests are organized by type:

- **Unit Tests**: Test individual components in isolation
- **Integration Tests**: Test API endpoints and service integration
- **E2E Tests**: Test complete workflows end-to-end

## Test Fixtures

Common fixtures are defined in `conftest.py`:

- `sample_metric_stream`: Sample time series data for testing
- `empty_metric_stream`: Empty DataFrame for edge case testing
- `sample_schema`: Sample database schema for NL2SQL testing
- `client`: FastAPI test client for API testing

## Writing Tests

### Example Unit Test

```python
def test_anomaly_detection_basic():
    """Test basic anomaly detection functionality."""
    engine = AnomalyDetectionEngine()
    # ... test implementation
```

### Example Integration Test

```python
def test_anomaly_detection_api(client, sample_metric_stream):
    """Test anomaly detection API endpoint."""
    response = client.post("/api/v1/anomalies/detect", json={...})
    assert response.status_code == 200
```

## Test Requirements

Install test dependencies:

```bash
pip install pytest pytest-cov pytest-asyncio httpx
```

See `requirements.txt` for full dependency list.

## Best Practices

1. **Clear Test Names**: Use descriptive test function names that explain what is being tested
2. **Arrange-Act-Assert**: Structure tests with clear setup, action, and verification
3. **Isolation**: Each test should be independent and not rely on other tests
4. **Fixtures**: Use fixtures for common test data and setup
5. **Mocking**: Mock external dependencies (APIs, databases) when appropriate
6. **Edge Cases**: Test both happy paths and error conditions
7. **Documentation**: Add docstrings explaining what each test verifies

## Coverage Goals

- Target: 80%+ code coverage
- Focus on critical paths: API endpoints, core business logic
- Exception handling should be thoroughly tested

## Continuous Integration

Tests should run automatically in CI/CD pipeline:
- On every commit
- Before merging PRs
- On scheduled builds

