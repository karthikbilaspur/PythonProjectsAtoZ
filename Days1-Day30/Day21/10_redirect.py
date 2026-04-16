#!/usr/bin/env python3
"""Redirect stdout to file using contextlib.redirect_stdout."""
from __future__ import annotations

import argparse
import contextlib
from pathlib import Path

def main() -> None:
    parser = argparse.ArgumentParser(description="Redirect stdout to file")
    parser.add_argument("file", type=Path, help="Output file")
    parser.add_argument("text", nargs="*", default=["Hello"], help="Text to print")
    args = parser.parse_args()

    with args.file.open("w") as f, contextlib.redirect_stdout(f):
        print(*args.text)
    print(f"Wrote to {args.file}")

if __name__ == "__main__":
    main()