#!/usr/bin/env python3
"""Demo contextlib.closing for objects with close()."""
from __future__ import annotations

import argparse
import contextlib
from pathlib import Path

class FakeResource:
    def __init__(self, name: str):
        self.name = name
        print(f"Open {self.name}")

    def close(self) -> None:
        print(f"Close {self.name}")

def main() -> None:
    parser = argparse.ArgumentParser(description="Demo closing() context")
    parser.add_argument("name", default="resource", help="Resource name")
    args = parser.parse_args()

    with contextlib.closing(FakeResource(args.name)) as r:
        print(f"Using {r.name}")
    print("Closed automatically")

if __name__ == "__main__":
    main()