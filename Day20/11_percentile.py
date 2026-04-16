#!/usr/bin/env python3
"""Calculate quantiles/percentiles"""
import sys, statistics

def main():
    if len(sys.argv) < 3:
        print("Usage: python 11_percentile.py <file> <p1> <p2>...")
        sys.exit(1)
    file = sys.argv[1]
    ps = [float(x) for x in sys.argv[2:]]
    with open(file) as f:
        data = sorted(float(x) for x in f if x.strip())
    for p in ps:
        q = statistics.quantiles(data, n=100, method='inclusive')[int(p)-1] if p == int(p) else statistics.quantiles(data, n=100)[int(p*100)-1]
        print(f"{p}th percentile: {q}")

if __name__ == "__main__":
    main()