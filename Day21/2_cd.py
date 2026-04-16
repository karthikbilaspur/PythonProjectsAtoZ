#!/usr/bin/env python3
"""Context manager to temporarily change directory."""
from __future__ import annotations

import argparse
import os
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

@contextmanager
def cd(path: Path) -> Iterator[Path]:
    """Change working directory, restore on exit."""
    prev = Path.cwd()
    os.chdir(path)
    try:
        yield path
    finally:
        os.chdir(prev)

def main() -> None:
    parser = argparse.ArgumentParser(description="Demo cd context manager")
    parser.add_argument("dir", type=Path, help="Directory to cd into")
    args = parser.parse_args()

    if not args.dir.is_dir():
        print(f"Error: not a directory: {args.dir}", file=sys.stderr)
        sys.exit(1)

    print(f"Before: {Path.cwd()}")
    with cd(args.dir):
        print(f"Inside: {Path.cwd()}")
    print(f"After: {Path.cwd()}")

if __name__ == "__main__":
    import sys
    main()