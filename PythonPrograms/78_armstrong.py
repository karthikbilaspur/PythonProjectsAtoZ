#!/usr/bin/env python3
"""
Armstrong Number Checker v2
Upgrades: Any digit count, range finder, CLI args, narcissistic numbers
"""
import argparse

GREEN = '\033[92m'
RED = '\033[91m'
CYAN = '\033[96m'
RESET = '\033[0m'

def is_armstrong(n):
    """Check if n is Armstrong/narcissistic for its digit count."""
    digits = str(n)
    power = len(digits)
    total = sum(int(d) ** power for d in digits)
    return total == n, total, power

def find_armstrong_range(start, end):
    """Find all Armstrong numbers in range."""
    return [n for n in range(start, end + 1) if is_armstrong(n)[0]]

def main():
    parser = argparse.ArgumentParser(description='Armstrong Checker v2')
    parser.add_argument('-c', '--check', type=int, help='Check single number')
    parser.add_argument('-r', '--range', nargs=2, type=int, metavar=('START', 'END'),
                        help='Find in range')
    parser.add_argument('--show-steps', action='store_true', help='Show calculation')
    args = parser.parse_args()

    if not args.check and not args.range:
        args.check = int(input("Enter number to check: "))

    if args.check is not None:
        n = args.check
        result, total, power = is_armstrong(n)
        if result:
            print(f"\n{GREEN}✓ {n} is an Armstrong number{RESET}")
        else:
            print(f"\n{RED}✗ {n} is NOT an Armstrong number{RESET}")

        if args.show_steps:
            digits = str(n)
            calc = ' + '.join([f"{d}^{power}" for d in digits])
            print(f"Calculation: {calc} = {total}")

    if args.range:
        start, end = args.range
        if end - start > 10**7:
            print("Range too large! Max 10,000,000")
            return
        nums = find_armstrong_range(start, end)
        print(f"\n{CYAN}Armstrong numbers {start}-{end}:{RESET}")
        print(", ".join(map(str, nums)) if nums else "None found")
        print(f"Total: {len(nums)}")

if __name__ == "__main__":
    main()