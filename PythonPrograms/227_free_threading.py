#!/usr/bin/env python3.13t
import threading
import time
import sys
import os

# This will be our C extension
try:
    import ft_counter
except ImportError:
    print("Build the extension first:")
    print("python setup.py build_ext --inplace")
    sys.exit(1)

def check_gil():
    """Check if running in free-threading build."""
    return hasattr(sys, '_is_gil_enabled') and not sys._is_gil_enabled()

def bench():
    print(f"Python: {sys.version}")
    print(f"Free-threading: {check_gil()}")
    print(f"GIL status: {sys._is_gil_enabled() if hasattr(sys, '_is_gil_enabled') else 'N/A'}")
    print(f"Extension GIL: {ft_counter.gil_status()}")

    cnt = ft_counter.Counter()
    n_threads = 8
    n_ops = 5_000_000

    def worker():
        for _ in range(n_ops):
            cnt.increment()

    threads = [threading.Thread(target=worker) for _ in range(n_threads)]
    start = time.time()
    for t in threads: t.start()
    for t in threads: t.join()
    dt = time.time() - start

    expected = n_threads * n_ops
    actual = cnt.get()
    print(f"\n{expected:,} increments across {n_threads} threads")
    print(f"Result: {actual:,}")
    print(f"Time: {dt:.3f}s  Rate: {expected/dt/1e6:.1f} Mops/s")
    print(f"Correct: {actual == expected}")

if __name__ == "__main__":
    bench()