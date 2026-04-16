#!/usr/bin/env python3
"""Compare mean, median, mode"""
import sys, statistics

def main():
    if len(sys.argv) < 2:
        print("Usage: python 12_mean_median_mode.py <numbers.txt>")
        sys.exit(1)
    with open(sys.argv[1]) as f:
        data = [float(x) for x in f if x.strip()]
    print(f"Mean: {statistics.mean(data):.3f}")
    print(f"Median: {statistics.median(data):.3f}")
    try:
        print(f"Mode: {statistics.mode(data):.3f}")
    except statistics.StatisticsError:
        print("Mode: no unique mode")

if __name__ == "__main__":
    main()