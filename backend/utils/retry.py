"""Auto-retry with exponential backoff utilities."""
from typing import Callable, TypeVar, Optional, Any
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    Retrying,
    RetryCallState
)
import logging
from functools import wraps

logger = logging.getLogger(__name__)

T = TypeVar('T')


def exponential_backoff_retry(
    max_retries: int = 3,
    initial_delay: float = 1.0,
    backoff_factor: float = 2.0,
    exceptions: tuple = (Exception,)
):
    """
    Decorator for auto-retry with exponential backoff.
    
    Args:
        max_retries: Maximum number of retry attempts
        initial_delay: Initial delay in seconds before first retry
        backoff_factor: Multiplier for exponential backoff
        exceptions: Tuple of exceptions to catch and retry on
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args, **kwargs) -> T:
            retrying = Retrying(
                stop=stop_after_attempt(max_retries),
                wait=wait_exponential(
                    multiplier=backoff_factor,
                    min=initial_delay,
                    max=60.0  # Cap at 60 seconds
                ),
                retry=retry_if_exception_type(exceptions),
                reraise=True,
                before_sleep=_log_retry
            )
            return retrying(func, *args, **kwargs)
        return wrapper
    return decorator


def _log_retry(retry_state: RetryCallState):
    """Log retry attempt."""
    logger.warning(
        f"Retrying {retry_state.fn.__name__} after "
        f"{retry_state.outcome.exception()}. "
        f"Attempt {retry_state.attempt_number}/{retry_state.retry_object.stop.max_attempt_number}"
    )


class RetryHandler:
    """Handler for retry logic with exponential backoff."""
    
    def __init__(
        self,
        max_retries: int = 3,
        initial_delay: float = 1.0,
        backoff_factor: float = 2.0
    ):
        self.max_retries = max_retries
        self.initial_delay = initial_delay
        self.backoff_factor = backoff_factor
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2.0, min=1.0, max=60.0),
        reraise=True
    )
    def execute_with_retry(self, func: Callable[..., T], *args, **kwargs) -> T:
        """Execute a function with retry logic."""
        return func(*args, **kwargs)

