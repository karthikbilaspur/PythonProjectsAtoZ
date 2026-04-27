#!/usr/bin/env python3
"""
Factorial Calculator v2
Upgrades: CLI args, trailing zeros formula, Stirling approximation, digit count
"""
import argparse
import math
import sys

CYAN = '\033[96m'
YELLOW = '\033[93m'
RESET = '\033[0m'

def factorial(n):
    """Iterative factorial for exact result."""
    if n < 0:
        return None
    result = 1
    for i in range(2, n + 1):
        result *= i
    return result

def trailing_zeros(n):
    """Count trailing zeros in n! without computing it."""
    count = 0
    i = 5
    while n // i >= 1:
        count += n // i
        i *= 5
    return count

def stirling_approx(n):
    """Stirling's approximation for large n."""
    if n == 0:
        return 1
    return math.sqrt(2 * math.pi * n) * (n / math.e) ** n

def main():
    parser = argparse.ArgumentParser(description='Factorial Calculator v2')
    parser.add_argument('n', type=int, help='Calculate n!')
    parser.add_argument('--zeros', action='store_true', help='Show trailing zeros only')
    parser.add_argument('--approx', action='store_true', help='Use Stirling approximation')
    parser.add_argument('--digits', action='store_true', help='Show digit count only')
    args = parser.parse_args()

    n = args.n
    if n < 0:
        print("Error: n must be non-negative")
        sys.exit(1)

    if args.zeros:
        zeros = trailing_zeros(n)
        print(f"{n}! has {CYAN}{zeros}{RESET} trailing zeros")
        return

    if args.approx or n > 1000:
        approx = stirling_approx(n)
        print(f"{n}! ≈ {YELLOW}{approx:.6e}{RESET} (Stirling approximation)")
        if n > 1000:
            print("Exact computation skipped for n > 1000")
        return

    result = factorial(n)
    digits = len(str(result))

    if args.digits:
        print(f"{n}! has {CYAN}{digits}{RESET} digits")
    else:
        if n <= 20:
            steps = " × ".join(map(str, range(1, n + 1))) or "1"
            print(f"{n}! = {steps} = {CYAN}{result}{RESET}")
        else:
            print(f"{n}! = {CYAN}{result}{RESET}")

        print(f"Digits: {digits}")
        print(f"Trailing zeros: {trailing_zeros(n)}")

if __name__ == "__main__":
    main()