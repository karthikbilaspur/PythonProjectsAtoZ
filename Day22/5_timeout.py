#!/usr/bin/env python3
"""asyncio.wait_for with timeout."""
from __future__ import annotations

import argparse
import asyncio

async def slow_task(delay: float) -> str:
    await asyncio.sleep(delay)
    return "done"

async def main_async(delay: float, timeout: float) -> None:
    try:
        res = await asyncio.wait_for(slow_task(delay), timeout=timeout)
        print(f"Result: {res}")
    except asyncio.TimeoutError:
        print(f"Error: task took > {timeout}s", file=sys.stderr)
        sys.exit(1)

def main() -> None:
    parser = argparse.ArgumentParser(description="Demo wait_for timeout")
    parser.add_argument("--delay", type=float, default=2.0, help="Task duration")
    parser.add_argument("--timeout", type=float, default=1.0, help="Max wait")
    args = parser.parse_args()
    asyncio.run(main_async(args.delay, args.timeout))

if __name__ == "__main__":
    import sys
    main()