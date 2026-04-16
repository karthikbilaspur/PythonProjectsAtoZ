#!/usr/bin/env python3
"""Drop into pdb debugger"""
import pdb

def buggy_sum(numbers):
    total = 0
    for n in numbers:
        total += n
        if n == 5:
            pdb.set_trace() # debugger starts here
    return total

def main():
    result = buggy_sum([1, 2, 5, 7])
    print(f"Result: {result}")

if __name__ == "__main__":
    main()