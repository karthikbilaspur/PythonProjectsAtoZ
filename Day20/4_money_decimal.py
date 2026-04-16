#!/usr/bin/env python3
"""Add floats vs Decimal for money"""
import sys
from decimal import Decimal, getcontext

def main():
    getcontext().prec = 28
    a, b = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ("0.1", "0.2")
    f_result = float(a) + float(b)
    d_result = Decimal(a) + Decimal(b)
    print(f"float: {a} + {b} = {f_result}")
    print(f"Decimal: {a} + {b} = {d_result}")
    print(f"Equal to 0.3? float={f_result == 0.3} Decimal={d_result == Decimal('0.3')}")

if __name__ == "__main__":
    main()