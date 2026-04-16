#!/usr/bin/env python3
"""Population vs sample stdev"""
import sys, statistics

def main():
    if len(sys.argv) < 2:
        print("Usage: python 13_stddev.py <numbers.txt>")
        sys.exit(1)
    with open(sys.argv[1]) as f:
        data = [float(x) for x in f if x.strip()]
    print(f"Sample stdev: {statistics.stdev(data):.3f}")
    print(f"Population stdev: {statistics.pstdev(data):.3f}")

if __name__ == "__main__":
    main()