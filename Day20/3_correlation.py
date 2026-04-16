#!/usr/bin/env python3
"""Correlation of 2 columns in CSV"""
import sys, csv, statistics

def main():
    if len(sys.argv) < 4:
        print("Usage: python 03_correlation.py <data.csv> <col1> <col2>")
        sys.exit(1)
    file, c1, c2 = sys.argv[1], sys.argv[2], sys.argv[3]
    x, y = [], []
    with open(file) as f:
        for row in csv.DictReader(f):
            x.append(float(row))
            y.append(float(row))
    r = statistics.correlation(x, y)
    print(f"Correlation {c1} vs {c2}: {r:.4f}")

if __name__ == "__main__":
    main()