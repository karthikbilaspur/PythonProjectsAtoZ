"""
Profile script and achieve 10x speedup with optimizations
Run: python 176_cprofile_optimize.py
"""
import cProfile
import pstats
import io
import math
import time

# ========== 1. SLOW VERSION - जानबूझकर खराब code ==========
def is_prime_slow(n):
    """बहुत slow prime check"""
    if n < 2:
        return False
    for i in range(2, n): # n तक check कर रहे हैं! बहुत गलत
        if n % i == 0:
            return False
    return True

def count_primes_slow(limit):
    """Slow तरीके से primes गिनो"""
    count = 0
    for num in range(2, limit):
        if is_prime_slow(num):
            count += 1
    return count

# ========== 2. OPTIMIZED VERSION - तेज code ==========
def is_prime_fast(n):
    """Optimized prime check"""
    if n < 2:
        return False
    if n == 2:
        return True
    if n % 2 == 0: # Even numbers skip करो
        return False
    # सिर्फ sqrt(n) तक check करो, और 2 का step लो
    for i in range(3, int(math.sqrt(n)) + 1, 2):
        if n % i == 0:
            return False
    return True

def count_primes_fast(limit):
    """Fast तरीके से primes गिनो"""
    if limit < 2:
        return 0
    count = 1 # 2 को count कर लिया
    # सिर्फ odd numbers check करो
    for num in range(3, limit, 2):
        if is_prime_fast(num):
            count += 1
    return count

# ========== 3. SUPER OPTIMIZED - Sieve of Eratosthenes ==========
def count_primes_sieve(limit):
    """सबसे तेज: Sieve algorithm O(n log log n)"""
    if limit < 2:
        return 0
    sieve = bytearray(b'\x01') * limit # True = prime
    sieve[0] = sieve[1] = 0 # 0 और 1 prime नहीं
    for i in range(2, int(math.sqrt(limit)) + 1):
        if sieve[i]:
            sieve[i*i : limit : i] = b'\x00' * len(range(i*i, limit, i))
    return sum(sieve)

# ========== 4. PROFILING HELPER ==========
def profile_func(func, *args):
    """किसी भी function को profile करो और stats दिखाओ"""
    pr = cProfile.Profile()
    pr.enable()

    start = time.time()
    result = func(*args)
    end = time.time()

    pr.disable()

    # Stats को string में capture करो
    s = io.StringIO()
    ps = pstats.Stats(pr, stream=s).sort_stats('cumulative')
    ps.print_stats(10) # Top 10 slowest functions

    return result, end - start, s.getvalue()

# ========== 5. RUN & COMPARE ==========
if __name__ == '__main__':
    LIMIT = 50000 # इतना बड़ा रखो कि फर्क दिखे

    print("=" * 70)
    print(f"GOAL: Count primes below {LIMIT}")
    print("=" * 70)

    # Test 1: SLOW
    print("\n1. SLOW VERSION:")
    result_slow, time_slow, stats_slow = profile_func(count_primes_slow, LIMIT)
    print(f"Result: {result_slow} primes")
    print(f"Time: {time_slow:.4f} seconds")
    print("\nTop time consumers:")
    print(stats_slow)

    # Test 2: FAST
    print("\n" + "=" * 70)
    print("2. FAST VERSION: sqrt + skip evens")
    result_fast, time_fast, stats_fast = profile_func(count_primes_fast, LIMIT)
    print(f"Result: {result_fast} primes")
    print(f"Time: {time_fast:.4f} seconds")
    print(f"Speedup: {time_slow / time_fast:.1f}x faster")
    print("\nTop time consumers:")
    print(stats_fast)

    # Test 3: SIEVE
    print("\n" + "=" * 70)
    print("3. SIEVE VERSION: Sieve of Eratosthenes")
    result_sieve, time_sieve, stats_sieve = profile_func(count_primes_sieve, LIMIT)
    print(f"Result: {result_sieve} primes")
    print(f"Time: {time_sieve:.4f} seconds")
    print(f"Speedup vs Slow: {time_slow / time_sieve:.1f}x faster")
    print(f"Speedup vs Fast: {time_fast / time_sieve:.1f}x faster")
    print("\nTop time consumers:")
    print(stats_sieve)