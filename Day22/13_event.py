#!/usr/bin/env python3
"""asyncio.Event to signal between tasks."""
from __future__ import annotations

import argparse
import asyncio

async def waiter(event: asyncio.Event, name: str) -> None:
    print(f"{name}: waiting")
    await event.wait()
    print(f"{name}: triggered")

async def setter(event: asyncio.Event, delay: float) -> None:
    await asyncio.sleep(delay)
    print("Setting event")
    event.set()

async def main_async(delay: float) -> None:
    event = asyncio.Event()
    await asyncio.gather(
        waiter(event, "A"),
        waiter(event, "B"),
        setter(event, delay),
    )

def main() -> None:
    parser = argparse.ArgumentParser(description="Event signal demo")
    parser.add_argument("--delay", type=float, default=1.0, help="Delay before set")
    args = parser.parse_args()
    asyncio.run(main_async(args.delay))

if __name__ == "__main__":
    main()