#!/usr/bin/env python3
"""Benchmark asyncio.gather vs sequential await."""
from __future__ import annotations

import argparse
import asyncio
import time

async def work(n: int) -> int:
    await asyncio.sleep(0.1)
    return n

async def sequential(n: int) -> list[int]:
    return [await work(i) for i in range(n)]

async def concurrent(n: int) -> list[int]:
    return await asyncio.gather(*(work(i) for i in range(n)))

async def main_async(n: int) -> None:
    t0 = time.perf_counter()
    await sequential(n)
    t1 = time.perf_counter()
    await concurrent(n)
    t2 = time.perf_counter()
    print(f"Sequential: {t1 - t0:.3f}s")
    print(f"Concurrent: {t2 - t1:.3f}s")
    print(f"Speedup: {(t1 - t0) / (t2 - t1):.1f}x")

def main() -> None:
    parser = argparse.ArgumentParser(description="Gather vs sequential benchmark")
    parser.add_argument("n", type=int, default=10, help="Tasks to run")
    args = parser.parse_args()
    asyncio.run(main_async(args.n))

if __name__ == "__main__":
    main()