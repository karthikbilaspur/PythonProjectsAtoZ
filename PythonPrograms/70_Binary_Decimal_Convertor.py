#!/usr/bin/env python3
"""
Binary/Decimal/Hex Converter v2
Upgrades: All bases 2-36, two's complement, bitwise ops
"""
import argparse

CYAN = '\033[96m'
RESET = '\033[0m'

def to_base(n, base):
    """Convert decimal to any base 2-36."""
    if base < 2 or base > 36:
        raise ValueError("Base must be 2-36")
    if n == 0:
        return "0"
    digits = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    result = ""
    neg = n < 0
    n = abs(n)
    while n:
        result = digits[n % base] + result
        n //= base
    return "-" + result if neg else result

def from_base(s, base):
    """Convert from any base 2-36 to decimal."""
    return int(s, base)

def twos_complement(n, bits=8):
    """Show two's complement representation."""
    if n >= 0:
        return format(n, f'0{bits}b')
    return format((1 << bits) + n, f'0{bits}b')

def main():
    parser = argparse.ArgumentParser(description='Base Converter v2')
    parser.add_argument('value', help='Value to convert')
    parser.add_argument('--from', dest='from_base', type=int, default=10, help='Input base 2-36')
    parser.add_argument('--to', dest='to_base', type=int, default=2, help='Output base 2-36')
    parser.add_argument('--twos', type=int, metavar='BITS', help="Show two's complement")
    parser.add_argument('--all', action='store_true', help='Show bin/oct/dec/hex')
    args = parser.parse_args()

    try:
        dec = from_base(args.value, args.from_base)
    except ValueError:
        print(f"Invalid digit for base {args.from_base}")
        return

    if args.all:
        print(f"Decimal: {dec}")
        print(f"Binary: {to_base(dec, 2)}")
        print(f"Octal: {to_base(dec, 8)}")
        print(f"Hex: {to_base(dec, 16)}")
    else:
        result = to_base(dec, args.to_base)
        print(f"{CYAN}{args.value} (base {args.from_base}) = {result} (base {args.to_base}){RESET}")

    if args.twos:
        tc = twos_complement(dec, args.twos)
        print(f"Two's complement {args.twos}-bit: {tc}")

if __name__ == "__main__":
    main()