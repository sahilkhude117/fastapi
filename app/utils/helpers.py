import asyncio
import time
from typing import Any, Callable
from functools import wraps
from app.core.logging_config import get_logger

logger = get_logger(__name__)


def async_retry(max_attempts: int = 3, delay: float = 1.0, backoff: float = 2.0):
    """
    Decorator for retrying async functions with exponential backoff.
    
    Args:
        max_attempts: Maximum number of retry attempts
        delay: Initial delay between retries (seconds)
        backoff: Backoff multiplier for delay
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            last_exception = None
            current_delay = delay
            
            for attempt in range(max_attempts):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt == max_attempts - 1:
                        break
                    
                    logger.warning(
                        f"Attempt {attempt + 1} failed, retrying in {current_delay}s",
                        function=func.__name__,
                        error=str(e),
                        attempt=attempt + 1,
                        max_attempts=max_attempts
                    )
                    
                    await asyncio.sleep(current_delay)
                    current_delay *= backoff
            
            logger.error(
                f"All {max_attempts} attempts failed",
                function=func.__name__,
                error=str(last_exception)
            )
            raise last_exception
        
        return wrapper
    return decorator


def timing_decorator(func: Callable):
    """
    Decorator to measure function execution time.
    
    Args:
        func: Function to measure
    """
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = await func(*args, **kwargs)
            execution_time = time.time() - start_time
            logger.info(
                f"Function executed successfully",
                function=func.__name__,
                execution_time=execution_time
            )
            return result
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(
                f"Function failed",
                function=func.__name__,
                execution_time=execution_time,
                error=str(e)
            )
            raise
    
    return wrapper


def sanitize_input(text: str, max_length: int = 1000) -> str:
    """
    Sanitize user input text.
    
    Args:
        text: Input text to sanitize
        max_length: Maximum allowed length
        
    Returns:
        Sanitized text
    """
    if not text:
        return ""
    
    # Remove excessive whitespace
    sanitized = " ".join(text.split())
    
    # Truncate if too long
    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length].rsplit(' ', 1)[0] + "..."
    
    return sanitized


def format_error_message(error: Exception, user_friendly: bool = True) -> str:
    """
    Format error message for display.
    
    Args:
        error: Exception to format
        user_friendly: Whether to return user-friendly message
        
    Returns:
        Formatted error message
    """
    if user_friendly:
        return "I'm sorry, but I encountered an error while processing your request. Please try again later."
    else:
        return f"{type(error).__name__}: {str(error)}"


def clean_discord_formatting(text: str) -> str:
    """
    Clean Discord formatting from text.
    
    Args:
        text: Text with Discord formatting
        
    Returns:
        Cleaned text
    """
    import re
    
    # Remove Discord mentions
    text = re.sub(r'<@!?\d+>', '', text)  # User mentions
    text = re.sub(r'<@&\d+>', '', text)   # Role mentions
    text = re.sub(r'<#\d+>', '', text)    # Channel mentions
    
    # Remove Discord formatting
    text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)  # Bold
    text = re.sub(r'\*(.*?)\*', r'\1', text)      # Italic
    text = re.sub(r'__(.*?)__', r'\1', text)      # Underline
    text = re.sub(r'~~(.*?)~~', r'\1', text)      # Strikethrough
    text = re.sub(r'`(.*?)`', r'\1', text)        # Inline code
    text = re.sub(r'```.*?\n(.*?)```', r'\1', text, flags=re.DOTALL)  # Code blocks
    
    # Clean up extra whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text


class RateLimiter:
    """Simple in-memory rate limiter."""
    
    def __init__(self):
        self.requests = {}
    
    def is_allowed(self, key: str, limit: int, window: int) -> bool:
        """
        Check if request is within rate limit.
        
        Args:
            key: Unique identifier for the requester
            limit: Maximum number of requests
            window: Time window in seconds
            
        Returns:
            True if request is allowed, False otherwise
        """
        current_time = time.time()
        
        if key not in self.requests:
            self.requests[key] = []
        
        # Remove old requests outside the window
        self.requests[key] = [
            req_time for req_time in self.requests[key]
            if current_time - req_time < window
        ]
        
        # Check if under limit
        if len(self.requests[key]) < limit:
            self.requests[key].append(current_time)
            return True
        
        return False


# Global instances
rate_limiter = RateLimiter()