#!/usr/bin/env python3
"""Demo nullcontext for optional context managers."""
from __future__ import annotations

import argparse
import contextlib
from pathlib import Path

def main() -> None:
    parser = argparse.ArgumentParser(description="Optional file logging")
    parser.add_argument("--log", type=Path, help="Log file. Omit for stdout")
    args = parser.parse_args()

    cm = args.log.open("w") if args.log else contextlib.nullcontext()
    with cm as f:
        print("Important message", file=f or sys.stdout)
    if args.log:
        print(f"Logged to {args.log}")

if __name__ == "__main__":
    import sys
    main()