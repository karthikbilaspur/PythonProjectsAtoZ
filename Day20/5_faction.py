#!/usr/bin/env python3
"""Float to Fraction"""
import sys
from fractions import Fraction

def main():
    if len(sys.argv) < 2:
        print("Usage: python 05_fraction.py <float>")
        sys.exit(1)
    val = float(sys.argv[1])
    frac = Fraction(val).limit_denominator()
    print(f"{val} = {frac} = {frac.numerator}/{frac.denominator}")

if __name__ == "__main__":
    main()