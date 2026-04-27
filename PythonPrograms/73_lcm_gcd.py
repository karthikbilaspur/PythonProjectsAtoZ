#!/usr/bin/env python3
"""
LCM/GCD Finder v2
Upgrades: Extended Euclidean, multiple numbers, CLI args, steps
"""
import argparse
from functools import reduce

CYAN = '\033[96m'
RESET = '\033[0m'

def extended_gcd(a, b):
    """Return gcd, x, y where ax + by = gcd."""
    if a == 0:
        return b, 0, 1
    g, x1, y1 = extended_gcd(b % a, a)
    x = y1 - (b // a) * x1
    y = x1
    return g, x, y

def gcd(a, b):
    return abs(a) if b == 0 else gcd(b, a % b)

def lcm(a, b):
    return abs(a * b) // gcd(a, b) if a and b else 0

def main():
    parser = argparse.ArgumentParser(description='LCM/GCD Finder v2')
    parser.add_argument('numbers', nargs='+', type=int, help='2 or more integers')
    parser.add_argument('--lcm', action='store_true', help='Find LCM')
    parser.add_argument('--gcd', action='store_true', help='Find GCD')
    parser.add_argument('--extended', action='store_true', help='Extended Euclidean for 2 nums')
    args = parser.parse_args()

    nums = args.numbers
    if len(nums) < 2:
        print("Need at least 2 numbers")
        return

    if not args.lcm and not args.gcd:
        args.gcd = args.lcm = True

    if args.gcd:
        result = reduce(gcd, nums)
        print(f"{CYAN}GCD{nums} = {result}{RESET}")

    if args.lcm:
        result = reduce(lcm, nums)
        print(f"{CYAN}LCM{nums} = {result}{RESET}")

    if args.extended and len(nums) == 2:
        g, x, y = extended_gcd(nums[0], nums[1])
        print(f"\nExtended Euclidean:")
        print(f"{nums[0]}({x}) + {nums[1]}({y}) = {g}")

if __name__ == "__main__":
    main()