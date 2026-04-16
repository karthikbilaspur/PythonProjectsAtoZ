# What it does: Custom with block timer using contextlib.contextmanager.

#!/usr/bin/env python3
import time
from contextlib import contextmanager

@contextmanager
def timer(name="Block"):
    start = time.perf_counter()
    yield
    print(f"{name} took {time.perf_counter()-start:.3f}s")

def main():
    with timer("Sleep 1s"):
        time.sleep(1)
    with timer("Sum 1M"):
        sum(range(1_000_000))

if __name__ == "__main__":
    main()