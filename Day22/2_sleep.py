#!/usr/bin/env python3
"""Compare asyncio.sleep vs time.sleep in event loop."""
from __future__ import annotations

import argparse
import asyncio
import time

async def demo_bad(delay: float) -> None:
    """Blocks the whole loop. Never do this."""
    print("Bad: blocking with time.sleep")
    time.sleep(delay)
    print("Bad: done")

async def demo_good(delay: float) -> None:
    """Yields control. Correct way."""
    print("Good: asyncio.sleep")
    await asyncio.sleep(delay)
    print("Good: done")

async def main_async(delay: float) -> None:
    await asyncio.gather(demo_good(delay), demo_good(delay))

def main() -> None:
    parser = argparse.ArgumentParser(description="Demo non-blocking sleep")
    parser.add_argument("--delay", type=float, default=1.0, help="Seconds to sleep")
    args = parser.parse_args()

    print("Running two tasks concurrently:")
    asyncio.run(main_async(args.delay))

if __name__ == "__main__":
    main()