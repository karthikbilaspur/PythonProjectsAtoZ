# What it does: Show speed-up of functools.lru_cache on Fibonacci.

#!/usr/bin/env python3
import sys
import time
from functools import lru_cache

def fib_slow(n): return n if n < 2 else fib_slow(n-1) + fib_slow(n-2)

@lru_cache(maxsize=None)
def fib_fast(n): return n if n < 2 else fib_fast(n-1) + fib_fast(n-2)

def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 35
    for func in [fib_slow, fib_fast]:
        start = time.perf_counter()
        res = func(n)
        print(f"{func.__name__}({n}) = {res} in {time.perf_counter()-start:.4f}s")

if __name__ == "__main__":
    main()