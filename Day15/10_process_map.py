#!/usr/bin/env python3
import sys
import time
from concurrent.futures import ProcessPoolExecutor

def is_prime(n):
    if n < 2: return False
    for i in range(2, int(n**0.5)+1):
        if n % i == 0: return False
    return True

def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 100000
    nums = range(limit)
    start = time.perf_counter()
    with ProcessPoolExecutor() as ex:
        primes = sum(ex.map(is_prime, nums))
    print(f"Primes < {limit}: {primes} found in {time.perf_counter()-start:.2f}s")

if __name__ == "__main__":
    main()