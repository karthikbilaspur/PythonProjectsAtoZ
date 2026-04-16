#!/usr/bin/env python3
"""asyncio.shield to protect task from cancellation."""
from __future__ import annotations

import argparse
import asyncio

async def critical(delay: float) -> str:
    try:
        print("Critical start")
        await asyncio.sleep(delay)
        print("Critical end")
        return "saved"
    except asyncio.CancelledError:
        print("Critical cancelled but finishing anyway")
        await asyncio.sleep(0.2)
        return "saved anyway"

async def main_async(delay: float, cancel_after: float) -> None:
    task = asyncio.create_task(asyncio.shield(critical(delay)))
    await asyncio.sleep(cancel_after)
    task.cancel()
    try:
        res = await task
        print(f"Result: {res}")
    except asyncio.CancelledError:
        print("Task was cancelled")

def main() -> None:
    parser = argparse.ArgumentParser(description="Demo shield from cancel")
    parser.add_argument("--delay", type=float, default=2.0, help="Work time")
    parser.add_argument("--cancel", type=float, default=1.0, help="Cancel after")
    args = parser.parse_args()
    asyncio.run(main_async(args.delay, args.cancel))

if __name__ == "__main__":
    main()