#!/usr/bin/env python3
"""asyncio.as_completed to process results as they finish."""
from __future__ import annotations

import argparse
import asyncio
import random

async def work(i: int) -> tuple[int, float]:
    delay = random.uniform(0.1, 1.0)
    await asyncio.sleep(delay)
    return i, delay

async def main_async(n: int) -> None:
    tasks = [asyncio.create_task(work(i)) for i in range(n)]
    for fut in asyncio.as_completed(tasks):
        i, delay = await fut
        print(f"Task {i} done in {delay:.3f}s")

def main() -> None:
    parser = argparse.ArgumentParser(description="Process tasks as they complete")
    parser.add_argument("n", type=int, default=5, help="Number of tasks")
    args = parser.parse_args()
    asyncio.run(main_async(args.n))

if __name__ == "__main__":
    main()