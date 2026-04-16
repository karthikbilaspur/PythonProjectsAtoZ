#!/usr/bin/env python3
"""Demo contextlib.suppress to ignore specific exceptions."""
from __future__ import annotations

import argparse
import contextlib
from pathlib import Path

def main() -> None:
    parser = argparse.ArgumentParser(description="Delete file, ignore if missing")
    parser.add_argument("file", type=Path, help="File to delete")
    args = parser.parse_args()

    with contextlib.suppress(FileNotFoundError):
        args.file.unlink()
        print(f"Deleted {args.file}")
    print("No error even if file was missing")

if __name__ == "__main__":
    main()