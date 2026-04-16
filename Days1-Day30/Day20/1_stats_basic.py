#!/usr/bin/env python3
"""Mean, median, stdev of numbers from file"""
import sys, statistics

def main():
    if len(sys.argv) < 2:
        print("Usage: python 01_stats_basic.py <numbers.txt>")
        sys.exit(1)
    with open(sys.argv[1]) as f:
        nums = [float(x) for x in f if x.strip()]
    print(f"Count: {len(nums)}")
    print(f"Mean: {statistics.mean(nums):.3f}")
    print(f"Median: {statistics.median(nums):.3f}")
    print(f"Stdev: {statistics.stdev(nums):.3f}")

if __name__ == "__main__":
    main()