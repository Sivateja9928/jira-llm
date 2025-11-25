"""
Retry logic with exponential backoff for handling transient failures.
"""
import time
import logging
from functools import wraps
from typing import Callable, Type, Tuple

logger = logging.getLogger(__name__)


class RateLimitError(Exception):
    """Raised when API rate limit is hit (HTTP 429)."""
    pass


class TransientError(Exception):
    """Raised for temporary errors that should be retried."""
    pass


def exponential_backoff(attempt: int, base_seconds: float = 2.0) -> float:
    """
    Calculate exponential backoff time.
    
    Args:
        attempt: Current retry attempt (0-indexed)
        base_seconds: Base time in seconds
        
    Returns:
        Sleep time in seconds
    """
    return base_seconds * (2 ** attempt)


def retry_with_backoff(
    max_retries: int = 5,
    base_seconds: float = 2.0,
    exceptions: Tuple[Type[Exception], ...] = (TransientError, RateLimitError)
):
    """
    Decorator for retrying functions with exponential backoff.
    
    Args:
        max_retries: Maximum number of retry attempts
        base_seconds: Base seconds for exponential backoff
        exceptions: Tuple of exceptions to catch and retry
        
    Returns:
        Decorated function
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    
                    if attempt == max_retries:
                        logger.error(
                            f"Max retries ({max_retries}) reached for {func.__name__}. "
                            f"Last error: {e}"
                        )
                        raise
                    
                    # Calculate backoff time
                    if isinstance(e, RateLimitError):
                        sleep_time = 60  # Fixed wait for rate limits
                        logger.warning(
                            f"Rate limit hit in {func.__name__}. "
                            f"Waiting {sleep_time}s before retry {attempt + 1}/{max_retries}"
                        )
                    else:
                        sleep_time = exponential_backoff(attempt, base_seconds)
                        logger.warning(
                            f"Transient error in {func.__name__}: {e}. "
                            f"Retrying in {sleep_time:.2f}s (attempt {attempt + 1}/{max_retries})"
                        )
                    
                    time.sleep(sleep_time)
            
            # Should never reach here, but just in case
            raise last_exception
        
        return wrapper
    return decorator