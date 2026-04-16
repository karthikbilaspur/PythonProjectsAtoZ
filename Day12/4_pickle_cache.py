#What it does: Cache function results to .pkl so second run is instant.

#!/usr/bin/env python3
import pickle
import time
from pathlib import Path

CACHE = Path("cache.pkl")

def expensive_calc(n):
    print("Calculating...")
    time.sleep(2) # simulate work
    return n * n

def get_cached(n):
    if CACHE.exists():
        data = pickle.loads(CACHE.read_bytes())
        if data.get('n') == n:
            print("Loaded from cache")
            return data['result']

    result = expensive_calc(n)
    CACHE.write_bytes(pickle.dumps({'n': n, 'result': result}))
    return result

def main():
    print(get_cached(42))

if __name__ == "__main__":
    main()