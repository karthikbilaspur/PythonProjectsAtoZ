import sys
import time
import multiprocessing as mp

def is_prime(n):
    if n < 2:
        return False
    if n == 2:
        return True
    if n % 2 == 0:
        return False
    i = 3
    while i * i <= n:
        if n % i == 0:
            return False
        i += 2
    return True

def count_primes(limit):
    return sum(1 for x in range(limit) if is_prime(x))

if __name__ == "__main__":
    n_workers = int(sys.argv[1]) if len(sys.argv) > 1 else mp.cpu_count()
    limits = [50000] * n_workers

    start = time.perf_counter()
    with mp.Pool(n_workers) as pool:
        results = pool.map(count_primes, limits)
    elapsed = time.perf_counter() - start

    print(f"Workers: {n_workers}")
    print(f"Results: {results}")
    print(f"Total primes counted: {sum(results)}")
    print(f"Time: {elapsed:.2f}s")