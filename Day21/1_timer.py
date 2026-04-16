#!/usr/bin/env python3
"""
Context manager that prints elapsed time.

Part of Day 21: Context Managers & Descriptors
"""
from __future__ import annotations

import argparse
import time
from contextlib import contextmanager
from typing import Iterator

@contextmanager
def timer(label: str = "Block") -> Iterator[None]:
    """Print elapsed time for a code block."""
    start = time.perf_counter()
    try:
        yield
    finally:
        elapsed = time.perf_counter() - start
        print(f"{label} took {elapsed:.6f} s")

def main() -> None:
    parser = argparse.ArgumentParser(description="Demo timer context manager")
    parser.add_argument("--label", default="Demo", help="Label for timing block")
    parser.add_argument("--work", type=float, default=0.5, help="Seconds to sleep")
    args = parser.parse_args()

    with timer(args.label):
        time.sleep(args.work)
    print("Done")

if __name__ == "__main__":
    main()