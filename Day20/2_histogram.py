#!/usr/bin/env python3
"""Text histogram from numbers file"""
import sys, statistics
from collections import Counter

def main():
    if len(sys.argv) < 2:
        print("Usage: python 02_histogram.py <numbers.txt>")
        sys.exit(1)
    with open(sys.argv[1]) as f:
        nums = [int(float(x)) for x in f if x.strip()]
    counts = Counter(nums)
    for k in sorted(counts):
        bar = '#' * counts[k]
        print(f"{k:>3} | {bar} {counts[k]}")

if __name__ == "__main__":
    main()