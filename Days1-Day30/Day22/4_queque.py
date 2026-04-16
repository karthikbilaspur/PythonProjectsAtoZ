#!/usr/bin/env python3
"""asyncio.Queue producer/consumer pattern."""
from __future__ import annotations

import argparse
import asyncio
import random

async def producer(q: asyncio.Queue[int], n: int) -> None:
    for i in range(n):
        await asyncio.sleep(random.uniform(0.1, 0.3))
        await q.put(i)
        print(f"Produced {i}")
    await q.put(None) # sentinel

async def consumer(q: asyncio.Queue[int | None]) -> None:
    while True:
        item = await q.get()
        if item is None:
            q.task_done()
            break
        await asyncio.sleep(random.uniform(0.2, 0.5))
        print(f"Consumed {item}")
        q.task_done()

async def main_async(n: int) -> None:
    q: asyncio.Queue[int | None] = asyncio.Queue(maxsize=3)
    await asyncio.gather(producer(q, n), consumer(q))
    await q.join()
    print("Queue drained")

def main() -> None:
    parser = argparse.ArgumentParser(description="Queue producer/consumer")
    parser.add_argument("n", type=int, default=5, help="Items to produce")
    args = parser.parse_args()
    asyncio.run(main_async(args.n))

if __name__ == "__main__":
    main()