#  What it does: Generate all orderings of input chars with itertools.permutations.

#!/usr/bin/env python3
import sys
from itertools import permutations

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 07_permutations.py abc")
        sys.exit(1)
    for p in permutations(sys.argv[1]):
        print(''.join(p))

if __name__ == "__main__":
    main()