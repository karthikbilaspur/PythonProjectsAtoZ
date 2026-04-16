#!/usr/bin/env python3
"""Random sample of N lines from file"""
import sys, random

def main():
    if len(sys.argv) < 3:
        print("Usage: python 09_sample.py <file> <n>")
        sys.exit(1)
    file, n = sys.argv[1], int(sys.argv[2])
    with open(file) as f:
        lines = f.readlines()
    sample = random.sample(lines, min(n, len(lines)))
    for line in sample:
        print(line.rstrip())

if __name__ == "__main__":
    main()