#!/usr/bin/env python3
"""asyncio.to_thread for blocking I/O."""
from __future__ import annotations

import argparse
import asyncio
import time
from pathlib import Path

def blocking_read(path: Path) -> int:
    """Simulate slow disk read."""
    time.sleep(1)
    return len(path.read_bytes())

async def main_async(files: list[Path]) -> None:
    tasks = [asyncio.to_thread(blocking_read, p) for p in files]
    sizes = await asyncio.gather(*tasks)
    for p, s in zip(files, sizes):
        print(f"{p}: {s} bytes")

def main() -> None:
    parser = argparse.ArgumentParser(description="Read files via to_thread")
    parser.add_argument("files", nargs="+", type=Path, help="Files to read")
    args = parser.parse_args()
    for p in args.files:
        if not p.exists():
            print(f"Error: not found: {p}", file=sys.stderr)
            sys.exit(1)
    asyncio.run(main_async(args.files))

if __name__ == "__main__":
    import sys
    main()