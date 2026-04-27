"""
152_multiprocessing_pool.py
Demo: Use all CPU cores for CPU-bound tasks with multiprocessing.Pool
Run: python 152_multiprocessing_pool.py
"""
import time
import os
import math
from multiprocessing import Pool, cpu_count, freeze_support
from concurrent.futures import ProcessPoolExecutor

# ==================== CPU-BOUND TASK ====================
def is_prime(n: int) -> bool:
    """Check if n is prime. CPU-bound, no I/O."""
    if n < 2:
        return False
    if n == 2:
        return True
    if n % 2 == 0:
        return False
    # Only check odd divisors up to sqrt(n)
    limit = int(math.sqrt(n)) + 1
    for i in range(3, limit, 2):
        if n % i == 0:
            return False
    return True

def count_primes_in_range(args: tuple[int, int]) -> tuple[int, int]:
    """Count primes in [start, end). Returns (range_start, count)"""
    start, end = args
    count = 0
    for num in range(start, end):
        if is_prime(num):
            count += 1
    return start, count

# ==================== BENCHMARKS ====================
def run_serial(start: int, end: int, chunk_size: int) -> tuple[int, float]:
    """Single-core version for baseline"""
    print(f"Running serial on 1 core...")
    t0 = time.perf_counter()
    total = 0
    # Break into same chunks as parallel for fair comparison
    for chunk_start in range(start, end, chunk_size):
        chunk_end = min(chunk_start + chunk_size, end)
        _, count = count_primes_in_range((chunk_start, chunk_end))
        total += count
    t1 = time.perf_counter()
    return total, t1 - t0

def run_pool_map(start: int, end: int, chunk_size: int, processes: int) -> tuple[int, float]:
    """Multiprocessing.Pool.map - simplest API"""
    print(f"Running Pool.map on {processes} cores...")
    chunks = [(s, min(s + chunk_size, end)) for s in range(start, end, chunk_size)]
    
    t0 = time.perf_counter()
    with Pool(processes=processes) as pool:
        results = pool.map(count_primes_in_range, chunks)
    total = sum(count for _, count in results)
    t1 = time.perf_counter()
    return total, t1 - t0

def run_pool_imap(start: int, end: int, chunk_size: int, processes: int) -> tuple[int, float]:
    """Pool.imap_unordered - returns results as they finish, less memory"""
    print(f"Running Pool.imap_unordered on {processes} cores...")
    chunks = [(s, min(s + chunk_size, end)) for s in range(start, end, chunk_size)]
    
    t0 = time.perf_counter()
    total = 0
    with Pool(processes=processes) as pool:
        # imap_unordered returns iterator, good for huge result sets
        for _, count in pool.imap_unordered(count_primes_in_range, chunks):
            total += count
    t1 = time.perf_counter()
    return total, t1 - t0

def run_executor_map(start: int, end: int, chunk_size: int, processes: int) -> tuple[int, float]:
    """ProcessPoolExecutor - modern API from concurrent.futures"""
    print(f"Running ProcessPoolExecutor on {processes} cores...")
    chunks = [(s, min(s + chunk_size, end)) for s in range(start, end, chunk_size)]
    
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=processes) as executor:
        results = executor.map(count_primes_in_range, chunks)
        total = sum(count for _, count in results)
    t1 = time.perf_counter()
    return total, t1 - t0

def main():
    # Windows needs this guard
    freeze_support()
    
    START, END = 1_000_000, 1_500_000 # Range to check
    CHUNK_SIZE = 10_000 # Each process handles 10k numbers
    CORES = cpu_count()
    
    print(f"CPU count: {CORES}")
    print(f"Finding primes in range [{START:,}, {END:,})")
    print(f"Chunk size: {CHUNK_SIZE:,}\n")
    
    # 1. Serial baseline
    total_serial, t_serial = run_serial(START, END, CHUNK_SIZE)
    print(f"Result: {total_serial:,} primes in {t_serial:.2f}s\n")
    
    # 2. Pool.map
    total_map, t_map = run_pool_map(START, END, CHUNK_SIZE, CORES)
    print(f"Result: {total_map:,} primes in {t_map:.2f}s")
    print(f"Speedup vs serial: {t_serial/t_map:.1f}x\n")
    
    # 3. Pool.imap_unordered 
    total_imap, t_imap = run_pool_imap(START, END, CHUNK_SIZE, CORES)
    print(f"Result: {total_imap:,} primes in {t_imap:.2f}s")
    print(f"Speedup vs serial: {t_serial/t_imap:.1f}x\n")
    
    # 4. ProcessPoolExecutor
    total_exec, t_exec = run_executor_map(START, END, CHUNK_SIZE, CORES)
    print(f"Result: {total_exec:,} primes in {t_exec:.2f}s")
    print(f"Speedup vs serial: {t_serial/t_exec:.1f}x\n")
    
    assert total_serial == total_map == total_imap == total_exec
    print("All methods agree. Pool is the way for CPU-bound work.")

if __name__ == "__main__":
    main()