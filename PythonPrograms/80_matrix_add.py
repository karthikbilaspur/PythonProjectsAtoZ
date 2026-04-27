#!/usr/bin/env python3
"""
Matrix Addition v2
Upgrades: CLI args, file input, validation, pretty print, subtraction
"""
import argparse
import sys

CYAN = '\033[96m'
RED = '\033[91m'
RESET = '\033[0m'

def parse_matrix(s):
    """Parse '1,2;3,4' format into 2D list."""
    try:
        rows = s.split(';')
        return [[float(x) for x in row.split(',')] for row in rows]
    except:
        raise ValueError("Invalid matrix format. Use: 1,2;3,4")

def read_matrix_file(filename):
    """Read matrix from CSV-like file."""
    with open(filename) as f:
        return [[float(x) for x in line.strip().split(',')] for line in f if line.strip()]

def validate_addition(a, b):
    """Check if matrices can be added."""
    if len(a)!= len(b):
        return False, "Row count mismatch"
    if any(len(ra)!= len(rb) for ra, rb in zip(a, b)):
        return False, "Column count mismatch"
    return True, ""

def add_matrices(a, b):
    """Add two matrices."""
    return [[a[i][j] + b[i][j] for j in range(len(a[0]))] for i in range(len(a))]

def sub_matrices(a, b):
    """Subtract matrices."""
    return [[a[i][j] - b[i][j] for j in range(len(a[0]))] for i in range(len(a))]

def print_matrix(m, name="Matrix"):
    """Pretty print matrix."""
    print(f"\n{CYAN}{name}:{RESET}")
    for row in m:
        print("[" + ", ".join(f"{x:8.2f}" for x in row) + "]")

def main():
    parser = argparse.ArgumentParser(description='Matrix Addition v2')
    parser.add_argument('-a', '--matrix-a', help="Matrix A: '1,2;3,4' or file")
    parser.add_argument('-b', '--matrix-b', help="Matrix B: '1,2;3,4' or file")
    parser.add_argument('--sub', action='store_true', help='Subtract instead of add')
    parser.add_argument('-o', '--output', help='Save result to file')
    args = parser.parse_args()

    # Get matrices
    try:
        if not args.matrix_a:
            args.matrix_a = input("Matrix A (1,2;3,4): ")
        if not args.matrix_b:
            args.matrix_b = input("Matrix B (1,2;3,4): ")

        # Parse from string or file
        A = read_matrix_file(args.matrix_a) if ',' not in args.matrix_a else parse_matrix(args.matrix_a)
        B = read_matrix_file(args.matrix_b) if ',' not in args.matrix_b else parse_matrix(args.matrix_b)

    except Exception as e:
        print(f"{RED}Error: {e}{RESET}")
        sys.exit(1)

    # Validate
    valid, msg = validate_addition(A, B)
    if not valid:
        print(f"{RED}Error: {msg}{RESET}")
        sys.exit(1)

    # Compute
    result = sub_matrices(A, B) if args.sub else add_matrices(A, B)
    op = "-" if args.sub else "+"

    # Display
    print_matrix(A, "Matrix A")
    print(f"\n {op}")
    print_matrix(B, "Matrix B")
    print(f"\n =")
    print_matrix(result, "Result")

    if args.output:
        with open(args.output, 'w') as f:
            for row in result:
                f.write(','.join(map(str, row)) + '\n')
        print(f"\n{CYAN}Saved to {args.output}{RESET}")

if __name__ == "__main__":
    main()