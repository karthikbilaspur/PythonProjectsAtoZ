#!/usr/bin/env python3
"""Create, cancel, and monitor asyncio Tasks."""
from __future__ import annotations

import argparse
import asyncio

async def worker(name: str, work: float) -> str:
    try:
        print(f"{name}: start {work}s")
        await asyncio.sleep(work)
        print(f"{name}: done")
        return f"{name} ok"
    except asyncio.CancelledError:
        print(f"{name}: cancelled")
        raise

async def main_async(work: float, cancel_after: float) -> None:
    t1 = asyncio.create_task(worker("A", work))
    t2 = asyncio.create_task(worker("B", work * 2))

    await asyncio.sleep(cancel_after)
    t1.cancel()

    results = await asyncio.gather(t1, t2, return_exceptions=True)
    print(f"Results: {results}")

def main() -> None:
    parser = argparse.ArgumentParser(description="Task create/cancel demo")
    parser.add_argument("--work", type=float, default=2.0, help="Work time for task A")
    parser.add_argument("--cancel", type=float, default=1.0, help="Cancel A after N sec")
    args = parser.parse_args()
    asyncio.run(main_async(args.work, args.cancel))

if __name__ == "__main__":
    main()