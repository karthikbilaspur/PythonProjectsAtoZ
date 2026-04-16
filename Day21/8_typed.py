#!/usr/bin/env python3
"""Descriptor that enforces type on attributes."""
from __future__ import annotations

import argparse
from typing import Any

class Typed:
    """Descriptor: enforce type on set."""
    def __init__(self, name: str, expected: type):
        self.name = name
        self.expected = expected

    def __set__(self, obj: Any, value: Any) -> None:
        if not isinstance(value, self.expected):
            raise TypeError(f"{self.name} must be {self.expected.__name__}")
        obj.__dict__[self.name] = value

    def __get__(self, obj: Any, cls: type | None = None) -> Any:
        return obj.__dict__.get(self.name)

class Person:
    name = Typed("name", str)
    age = Typed("age", int)

    def __init__(self, name: str, age: int):
        self.name = name
        self.age = age

def main() -> None:
    parser = argparse.ArgumentParser(description="Demo typed descriptor")
    parser.add_argument("name", help="Person name")
    parser.add_argument("age", type=int, help="Person age")
    args = parser.parse_args()

    try:
        p = Person(args.name, args.age)
        print(f"Created: {p.name}, {p.age}")
        p.age = "bad" # type: ignore
    except TypeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    import sys
    main()