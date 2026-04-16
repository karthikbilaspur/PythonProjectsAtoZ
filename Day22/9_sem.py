#!/usr/bin/env python3
"""asyncio.Semaphore to limit concurrency."""
from __future__ import annotations

import argparse
import asyncio
import random

async def worker(sem: asyncio.Semaphore, i: int) -> None:
    async with sem:
        print(f"Start {i}")
        await asyncio.sleep(random.uniform(0.5, 1.5))
        print(f"End {i}")

async def main_async(n: int, limit: int) -> None:
    sem = asyncio.Semaphore(limit)
    await asyncio.gather(*(worker(sem, i) for i in range(n)))

def main() -> None:
    parser = argparse.ArgumentParser(description="Semaphore limit concurrency")
    parser.add_argument("n", type=int, default=10, help="Total tasks")
    parser.add_argument("--limit", type=int, default=3, help="Max concurrent")
    args = parser.parse_args()
    asyncio.run(main_async(args.n, args.limit))

if __name__ == "__main__":
    main()