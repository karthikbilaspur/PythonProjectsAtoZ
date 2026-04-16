#!/usr/bin/env python3
"""
Fetch multiple URLs concurrently with asyncio.gather.

Part of Day 22: Asyncio & Coroutines
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from urllib.request import urlopen

async def fetch_one(url: str, timeout: float) -> tuple[str, int | str]:
    """Fetch URL in thread to avoid blocking loop. Return status or error."""
    loop = asyncio.get_running_loop()
    try:
        def _fetch() -> int:
            with urlopen(url, timeout=timeout) as r:
                return r.status
        status = await loop.run_in_executor(None, _fetch)
        return url, status
    except Exception as e:
        return url, f"Error: {e.__class__.__name__}"

async def fetch_all(urls: list[str], timeout: float) -> None:
    results = await asyncio.gather(*(fetch_one(u, timeout) for u in urls))
    for url, res in results:
        print(f"{url} -> {res}")

def main() -> None:
    parser = argparse.ArgumentParser(description="Concurrent URL fetch")
    parser.add_argument("urls", nargs="+", help="URLs to fetch")
    parser.add_argument("--timeout", type=float, default=10.0, help="Per-request timeout")
    args = parser.parse_args()

    try:
        asyncio.run(fetch_all(args.urls, args.timeout))
    except KeyboardInterrupt:
        print("\nCancelled", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()