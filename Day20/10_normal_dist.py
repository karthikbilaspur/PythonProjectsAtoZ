#!/usr/bin/env python3
"""Generate N samples from normal distribution"""
import sys, random, statistics

def main():
    mu = float(sys.argv[1]) if len(sys.argv) > 1 else 0
    sigma = float(sys.argv[2]) if len(sys.argv) > 2 else 1
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 1000
    data = [random.gauss(mu, sigma) for _ in range(n)]
    print(f"Generated {n} samples: mu={mu} sigma={sigma}")
    print(f"Sample mean: {statistics.mean(data):.3f}")
    print(f"Sample stdev: {statistics.stdev(data):.3f}")

if __name__ == "__main__":
    main()