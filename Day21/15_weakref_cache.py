#!/usr/bin/env python3
"""Demo weakref to avoid circular references in caches."""
from __future__ import annotations

import argparse
import weakref
from typing import Any

class Cache:
    def __init__(self) -> None:
        self._cache: weakref.WeakValueDictionary[str, Any] = weakref.WeakValueDictionary()

    def get(self, key: str, factory) -> Any:
        if key in self._cache:
            print("Cache hit")
            return self._cache[key]
        print("Cache miss")
        obj = factory()
        self._cache[key] = obj
        return obj

class Big:
    def __init__(self, name: str):
        self.name = name
        print(f"Create {name}")

    def __del__(self) -> None:
        print(f"Delete {self.name}")

def main() -> None:
    parser = argparse.ArgumentParser(description="Demo weakref cache")
    parser.add_argument("key", default="obj", help="Cache key")
    args = parser.parse_args()

    cache = Cache()
    o1 = cache.get(args.key, lambda: Big(args.key))
    o2 = cache.get(args.key, lambda: Big(args.key))
    print(f"Same object: {o1 is o2}")
    del o1, o2
    print("After del: object may be GC'd")

if __name__ == "__main__":
    main()