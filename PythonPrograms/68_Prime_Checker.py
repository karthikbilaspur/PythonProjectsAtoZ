#!/usr/bin/env python3
"""
Prime Checker v2
Upgrades: Miller-Rabin, Sieve of Eratosthenes, CLI args, range export
"""
import argparse
import sys
import random

GREEN = '\033[92m'
RED = '\033[91m'
CYAN = '\033[96m'
RESET = '\033[0m'

def miller_rabin(n, k=5):
    """Probabilistic prime test for large numbers."""
    if n < 2:
        return False
    if n in (2, 3):
        return True
    if n % 2 == 0:
        return False

    # Write n-1 as d*2^r
    r, d = 0, n - 1
    while d % 2 == 0:
        r += 1
        d //= 2

    # Witness loop
    for _ in range(k):
        a = random.randrange(2, n - 1)
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(r - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True

def sieve(n):
    """Sieve of Eratosthenes up to n."""
    if n < 2:
        return []
    is_prime = [True] * (n + 1)
    is_prime[0] = is_prime[1] = False
    p = 2
    while p * p <= n:
        if is_prime[p]:
            for i in range(p * p, n + 1, p):
                is_prime[i] = False
        p += 1
    return [i for i, prime in enumerate(is_prime) if prime]

def is_prime_smart(n):
    """Use trial division < 10^6, Miller-Rabin >= 10^6."""
    if n < 10**6:
        if n < 2:
            return False
        if n == 2:
            return True
        if n % 2 == 0:
            return False
        for i in range(3, int(n**0.5) + 1, 2):
            if n % i == 0:
                return False
        return True
    return miller_rabin(n)

def main():
    parser = argparse.ArgumentParser(description='Prime Checker v2')
    parser.add_argument('-c', '--check', type=int, help='Check if number is prime')
    parser.add_argument('-r', '--range', nargs=2, type=int, metavar=('START', 'END'),
                        help='List primes in range')
    parser.add_argument('-o', '--output', help='Save primes to file')
    parser.add_argument('--sieve', action='store_true', help='Use sieve for ranges')
    args = parser.parse_args()

    if not args.check and not args.range:
        args.check = int(input("Enter number to check: "))

    if args.check is not None:
        n = args.check
        result = is_prime_smart(n)
        method = "Miller-Rabin" if n >= 10**6 else "Trial division"
        if result:
            print(f"\n{GREEN}✓ {n} is PRIME{RESET} ({method})")
        else:
            print(f"\n{RED}✗ {n} is NOT prime{RESET}")

    if args.range:
        start, end = args.range
        if end - start > 10**7:
            print("Range too large! Max 10,000,000")
            sys.exit(1)

        if args.sieve and start == 0:
            primes = [p for p in sieve(end) if p >= start]
        else:
            primes = [n for n in range(start, end + 1) if is_prime_smart(n)]

        print(f"\n{CYAN}Primes between {start} and {end}:{RESET}")
        print(", ".join(map(str, primes)))
        print(f"Total: {len(primes)}")

        if args.output:
            with open(args.output, 'w') as f:
                f.write('\n'.join(map(str, primes)))
            print(f"{CYAN}Saved to {args.output}{RESET}")

if __name__ == "__main__":
    main()