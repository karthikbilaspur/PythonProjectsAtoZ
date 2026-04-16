#!/usr/bin/env python3
"""asyncio.Lock to prevent race conditions."""
from __future__ import annotations

import argparse
import asyncio

async def worker(lock: asyncio.Lock, name: str, shared: list[int]) -> None:
    async with lock:
        print(f"{name}: enter")
        await asyncio.sleep(0.1)
        shared[0] += 1
        print(f"{name}: count={shared[0]}")

async def main_async(n: int) -> None:
    lock = asyncio.Lock()
    shared = [0]
    await asyncio.gather(*(worker(lock, f"T{i}", shared) for i in range(n)))
    print(f"Final: {shared[0]}")

def main() -> None:
    parser = argparse.ArgumentParser(description="Async lock demo")
    parser.add_argument("n", type=int, default=5, help="Number of tasks")
    args = parser.parse_args()
    asyncio.run(main_async(args.n))

if __name__ == "__main__":
    main()