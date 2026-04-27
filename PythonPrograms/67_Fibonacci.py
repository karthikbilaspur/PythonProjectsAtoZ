#!/usr/bin/env python3
"""
Fibonacci Generator v2
Upgrades: CLI args, memoization, Binet's formula, file export, golden ratio
"""
import argparse
import sys
from functools import lru_cache

GOLD = '\033[93m'
CYAN = '\033[96m'
RESET = '\033[0m'

@lru_cache(maxsize=None)
def fib_memo(n):
    """O(n) memoized Fibonacci - handles large n."""
    if n < 2:
        return n
    return fib_memo(n-1) + fib_memo(n-2)

def fib_binet(n):
    """O(1) Binet formula - accurate up to n~70."""
    if n > 70:
        return None
    phi = (1 + 5**0.5) / 2
    return round((phi**n - (1-phi)**n) / 5**0.5)

def fibonacci_sequence(count, use_binet=False):
    """Generate sequence with method indicator."""
    seq = []
    for i in range(count):
        val = fib_binet(i) if use_binet and i <= 70 else fib_memo(i)
        seq.append(val)
    return seq

def save_to_file(filename, seq):
    with open(filename, 'w') as f:
        f.write('\n'.join(map(str, seq)))
    print(f"{CYAN}Saved {len(seq)} numbers to {filename}{RESET}")

def main():
    parser = argparse.ArgumentParser(description='Fibonacci Generator v2')
    parser.add_argument('-n', '--count', type=int, help='First N numbers')
    parser.add_argument('-m', '--max', type=int, help='Up to max value')
    parser.add_argument('-o', '--output', help='Save to file')
    parser.add_argument('--binet', action='store_true', help='Use Binet formula')
    parser.add_argument('--ratio', action='store_true', help='Show golden ratio convergence')
    args = parser.parse_args()

    # Interactive fallback
    if not args.count and not args.max:
        args.count = int(input("How many Fibonacci numbers? ") or 10)

    if args.count:
        if args.count < 0 or args.count > 10000:
            print("Error: count must be 0-10000")
            sys.exit(1)
        seq = fibonacci_sequence(args.count, args.binet)
        print(f"\n{GOLD}First {args.count} Fibonacci numbers:{RESET}")
    else:
        seq = []
        i = 0
        while True:
            val = fib_memo(i)
            if val > args.max:
                break
            seq.append(val)
            i += 1
        print(f"\n{GOLD}Fibonacci numbers up to {args.max}:{RESET}")

    # Print with formatting
    for i, val in enumerate(seq):
        print(f"F({i:3}) = {val}")
        if args.ratio and i > 0:
            ratio = val / seq[i-1] if seq[i-1]!= 0 else 0
            print(f" ratio: {ratio:.10f}")

    if args.ratio and len(seq) > 1:
        print(f"\n{CYAN}Golden ratio φ ≈ 1.618033988749...{RESET}")

    if args.output:
        save_to_file(args.output, seq)

if __name__ == "__main__":
    main()