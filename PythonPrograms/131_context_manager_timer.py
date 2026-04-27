import time
import logging
from types import TracebackType
from typing import Optional, Type

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

class Timer:
    """
    Context manager to time a block of code.

    Usage:
        with Timer("database query"):
            run_query()
    """

    def __init__(self, name: str = "block", log_level: int = logging.INFO, precision: int = 4):
        self.name = name
        self.log_level = log_level
        self.precision = precision
        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None
        self.elapsed: Optional[float] = None

    def __enter__(self) -> 'Timer':
        """Called at the start of 'with' block"""
        self.start_time = time.perf_counter()
        logging.log(self.log_level, f"Starting '{self.name}'")
        return self # Lets you do: with Timer() as t:... then use t.elapsed

    def __exit__(
        self,
        exc_type: Optional[Type[BaseException]],
        exc_val: Optional[BaseException],
        exc_tb: Optional[TracebackType]
    ) -> bool:
        """Called at the end of 'with' block, even if exception occurs"""
        self.end_time = time.perf_counter()
        self.elapsed = self.end_time - self.start_time

        if exc_type is None:
            logging.log(
                self.log_level,
                f"Finished '{self.name}' in {self.elapsed:.{self.precision}f}s"
            )
        else:
            logging.error(
                f"'{self.name}' failed after {self.elapsed:.{self.precision}f}s "
                f"with {exc_type.__name__}: {exc_val}"
            )

        return False # Don't suppress exceptions - let them propagate

    def __repr__(self) -> str:
        if self.elapsed is not None:
            return f"<Timer '{self.name}': {self.elapsed:.{self.precision}f}s>"
        return f"<Timer '{self.name}': not started>"

# === DEMO ===
def simulate_work(seconds: float):
    """Helper to simulate time-consuming work"""
    time.sleep(seconds)

def risky_operation():
    """Helper that might fail"""
    time.sleep(0.1)
    raise ValueError("Something went wrong")

if __name__ == "__main__":
    print("=== Context Manager Timer Demo ===")

    # 1. Basic usage
    with Timer("list comprehension"):
        result = [i**2 for i in range(500_000)]
    print(f"Generated {len(result)} items\n")

    # 2. Access elapsed time after block
    with Timer("nested loops") as t:
        total = 0
        for i in range(1000):
            for j in range(1000):
                total += i * j
    print(f"Manual check: loop took {t.elapsed:.4f}s")
    print(f"Timer object: {t}\n")

    # 3. Exception handling - still logs time
    try:
        with Timer("risky operation"):
            risky_operation()
    except ValueError as e:
        print(f"Caught exception: {e}\n")

    # 4. Custom precision and log level
    with Timer("high precision task", precision=6, log_level=logging.DEBUG):
        simulate_work(0.12345)

    # 5. Nesting timers
    with Timer("outer task"):
        simulate_work(0.1)
        with Timer("inner task"):
            simulate_work(0.2)
        simulate_work(0.1)