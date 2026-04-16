#!/usr/bin/env python3
"""Simple file-based lock using context manager."""
from __future__ import annotations

import argparse
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

@contextmanager
def file_lock(path: Path) -> Iterator[None]:
    """Acquire file lock. Raises FileExistsError if locked."""
    try:
        path.touch(exist_ok=False)
        yield
    finally:
        path.unlink(missing_ok=True)

def main() -> None:
    parser = argparse.ArgumentParser(description="Demo file lock")
    parser.add_argument("lockfile", type=Path, help="Path for lock file")
    parser.add_argument("--hold", type=float, default=2.0, help="Seconds to hold lock")
    args = parser.parse_args()

    try:
        with file_lock(args.lockfile):
            print(f"Lock acquired: {args.lockfile}")
            time.sleep(args.hold)
        print("Lock released")
    except FileExistsError:
        print(f"Error: lock already held: {args.lockfile}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    import sys
    main()