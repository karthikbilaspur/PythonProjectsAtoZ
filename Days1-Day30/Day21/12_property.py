#!/usr/bin/env python3
"""Demo @property with setter validation."""
from __future__ import annotations

import argparse

class Circle:
    def __init__(self, radius: float):
        self.radius = radius

    @property
    def radius(self) -> float:
        return self._radius

    @radius.setter
    def radius(self, value: float) -> None:
        if value < 0:
            raise ValueError("Radius cannot be negative")
        self._radius = value

    @property
    def area(self) -> float:
        return 3.14159 * self._radius**2

def main() -> None:
    parser = argparse.ArgumentParser(description="Demo property setter")
    parser.add_argument("radius", type=float, help="Circle radius")
    args = parser.parse_args()

    try:
        c = Circle(args.radius)
        print(f"Radius: {c.radius}, Area: {c.area:.3f}")
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    import sys
    main()