import time
import functools
import logging
from typing import Callable, Any

# Set up basic logging so we see decorator output
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

def timer(func: Callable) -> Callable:
    """
    Decorator: Logs execution time of the function.
    Works with any function, preserves metadata with @wraps.
    """
    @functools.wraps(func)  # Preserves func.__name__, __doc__, etc.
    def wrapper(*args, **kwargs) -> Any:
        start = time.perf_counter()
        logging.info(f"Starting '{func.__name__}'")
        
        try:
            result = func(*args, **kwargs)
            return result
        finally:
            end = time.perf_counter()
            elapsed = end - start
            logging.info(f"Finished '{func.__name__}' in {elapsed:.4f}s")
    
    return wrapper

def retry(max_attempts: int = 3, delay: float = 1.0, backoff: float = 2.0, exceptions: tuple = (Exception,)):
    """
    Decorator factory: Retries function on specified exceptions.
    
    Args:
        max_attempts: Total tries before giving up
        delay: Initial wait time between retries in seconds
        backoff: Multiplier for delay after each failure. 2.0 = exponential backoff
        exceptions: Tuple of exception types to catch and retry on
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            current_delay = delay
            last_exception = None
            
            for attempt in range(1, max_attempts + 1):
                try:
                    if attempt > 1:
                        logging.warning(f"Retry {attempt}/{max_attempts} for '{func.__name__}' after {current_delay:.1f}s")
                    return func(*args, **kwargs)
                
                except exceptions as e:
                    last_exception = e
                    if attempt == max_attempts:
                        logging.error(f"'{func.__name__}' failed after {max_attempts} attempts: {e}")
                        raise  # Re-raise the last exception
                    
                    logging.warning(f"'{func.__name__}' failed on attempt {attempt}: {e}")
                    time.sleep(current_delay)
                    current_delay *= backoff  # Exponential backoff
            
        return wrapper
    return decorator

# === DEMO ===
import random

@timer
@retry(max_attempts=4, delay=0.5, backoff=2.0, exceptions=(ValueError, ConnectionError))
def flaky_api_call(success_rate: float = 0.3):
    """Simulates an unreliable API that fails randomly"""
    if random.random() > success_rate:
        raise ConnectionError("API timeout - server not responding")
    time.sleep(0.2)  # Simulate work
    return {"status": "success", "data": [1, 2, 3]}

@timer
def slow_calculation(n: int):
    """CPU-bound task to demo timer"""
    total = sum(i**2 for i in range(n))
    return total

if __name__ == "__main__":
    print("=== Decorator Demo ===")
    
    # 1. Timer alone
    print("\n1. Testing @timer:")
    result = slow_calculation(1_000_000)
    print(f"Result: {result}")
    
    # 2. Timer + Retry stacked
    print("\n2. Testing @timer + @retry stacked:")
    try:
        data = flaky_api_call(success_rate=0.4)
        print(f"API Response: {data}")
    except ConnectionError as e:
        print(f"Final failure: {e}")
    
    # 3. Retry with specific exception only
    @retry(max_attempts=3, exceptions=(ValueError,))
    def strict_function():
        raise TypeError("This won't be retried")  # Not in exceptions tuple
    
    print("\n3. Testing selective exception retry:")
    try:
        strict_function()
    except TypeError as e:
        print(f"Caught as expected: {e}")