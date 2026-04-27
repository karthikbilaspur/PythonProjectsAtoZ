#!/usr/bin/env python3
"""
Pascal's Triangle v2
Upgrades: CLI args, formatting, center alignment, export, sum properties
"""
import argparse
import math

CYAN = '\033[96m'
RESET = '\033[0m'

def pascal_row(n):
    """Generate nth row using combinations."""
    return [math.comb(n, k) for k in range(n + 1)]

def pascal_triangle(rows):
    """Generate full triangle."""
    return [pascal_row(i) for i in range(rows)]

def print_triangle(tri, center=True):
    """Pretty print triangle."""
    width = len(' '.join(map(str, tri[-1])))
    for row in tri:
        row_str = ' '.join(map(str, row))
        if center:
            print(row_str.center(width))
        else:
            print(row_str)

def main():
    parser = argparse.ArgumentParser(description="Pascal's Triangle v2")
    parser.add_argument('-n', '--rows', type=int, default=10, help='Number of rows')
    parser.add_argument('--no-center', action='store_true', help='Left align')
    parser.add_argument('--sums', action='store_true', help='Show row sums')
    parser.add_argument('-o', '--output', help='Save to file')
    args = parser.parse_args()

    if args.rows < 1 or args.rows > 30:
        print("Error: rows must be 1-30")
        return

    tri = pascal_triangle(args.rows)
    print(f"\n{CYAN}Pascal's Triangle - {args.rows} rows{RESET}\n")
    print_triangle(tri, not args.no_center)

    if args.sums:
        print(f"\n{CYAN}Row sums (powers of 2):{RESET}")
        for i, row in enumerate(tri):
            print(f"Row {i}: {sum(row)} = 2^{i}")

    if args.output:
        with open(args.output, 'w') as f:
            for row in tri:
                f.write(' '.join(map(str, row)) + '\n')
        print(f"\n{CYAN}Saved to {args.output}{RESET}")

if __name__ == "__main__":
    main()