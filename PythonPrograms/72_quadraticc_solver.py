#!/usr/bin/env python3
"""
Quadratic Solver v2
Upgrades: completing the square, vertex form, complex roots, CLI args
"""
import argparse
import math
import cmath

CYAN = '\033[96m'
YELLOW = '\033[93m'
RESET = '\033[0m'

def solve(a, b, c):
    if a == 0:
        raise ValueError("a cannot be 0")
    d = b**2 - 4*a*c
    if d >= 0:
        x1 = (-b + math.sqrt(d)) / (2*a)
        x2 = (-b - math.sqrt(d)) / (2*a)
    else:
        x1 = (-b + cmath.sqrt(d)) / (2*a)
        x2 = (-b - cmath.sqrt(d)) / (2*a)
    return x1, x2, d

def complete_square(a, b, c):
    """Return vertex form a(x-h)² + k."""
    h = -b / (2*a)
    k = c - (b**2) / (4*a)
    return h, k

def main():
    parser = argparse.ArgumentParser(description='Quadratic Solver v2')
    parser.add_argument('a', type=float)
    parser.add_argument('b', type=float)
    parser.add_argument('c', type=float)
    parser.add_argument('--vertex', action='store_true', help='Show vertex form')
    parser.add_argument('--steps', action='store_true', help='Show steps')
    args = parser.parse_args()

    a, b, c = args.a, args.b, args.c
    print(f"\n{CYAN}Solving: {a}x² + {b}x + {c} = 0{RESET}\n")

    try:
        x1, x2, d = solve(a, b, c)
        h, k = complete_square(a, b, c)

        if args.steps:
            print(f"Discriminant: d = b² - 4ac = {b}² - 4({a})({c}) = {d}")

        print(f"Discriminant: {d}")
        if d > 0:
            print(f"{YELLOW}Two real roots{RESET}")
        elif d == 0:
            print(f"{YELLOW}One repeated root{RESET}")
        else:
            print(f"{YELLOW}Two complex roots{RESET}")

        print(f"\nx₁ = {x1}")
        if d!= 0:
            print(f"x₂ = {x2}")

        print(f"\nVertex: ({h:.4f}, {k:.4f})")

        if args.vertex:
            sign = '+' if h < 0 else '-'
            print(f"Vertex form: {a}(x {sign} {abs(h):.4f})² + {k:.4f}")

    except ValueError as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()