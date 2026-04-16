#!/usr/bin/env python3
"""Descriptor that caches property on first access."""
from __future__ import annotations

import argparse
from typing import Any, Callable

class lazyprop:
    """Descriptor: compute once, cache forever."""
    def __init__(self, func: Callable):
        self.func = func
        self.name = func.__name__

    def __get__(self, obj: Any, cls: type | None = None) -> Any:
        if obj is None:
            return self
        value = self.func(obj)
        setattr(obj, self.name, value)
        return value

class Data:
    def __init__(self, n: int):
        self.n = n

    @lazyprop
    def expensive(self) -> int:
        print("Computing expensive...")
        return sum(i * i for i in range(self.n))

def main() -> None:
    parser = argparse.ArgumentParser(description="Demo lazy property")
    parser.add_argument("n", type=int, default=100000, help="Range for computation")
    args = parser.parse_args()

    d = Data(args.n)
    print("Access 1:")
    print(d.expensive)
    print("Access 2:")
    print(d.expensive)

if __name__ == "__main__":
    main()