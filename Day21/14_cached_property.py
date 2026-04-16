#!/usr/bin/env python3
"""Demo functools.cached_property for expensive computed attrs."""
from __future__ import annotations

import argparse
import time
from functools import cached_property

class Data:
    def __init__(self, n: int):
        self.n = n

    @cached_property
    def total(self) -> int:
        print("Computing total...")
        time.sleep(0.5)
        return sum(range(self.n))

def main() -> None:
    parser = argparse.ArgumentParser(description="Demo cached_property")
    parser.add_argument("n", type=int, default=1000000, help="Range to sum")
    args = parser.parse_args()

    d = Data(args.n)
    print("First access:")
    print(d.total)
    print("Second access:")
    print(d.total)

if __name__ == "__main__":
    main()