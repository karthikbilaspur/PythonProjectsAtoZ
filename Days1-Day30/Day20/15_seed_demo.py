#!/usr/bin/env python3
"""Show that seed makes random repeatable"""
import sys, random

def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 42
    random.seed(seed)
    print(f"Seed: {seed}")
    print(f"Random 1: {random.random()}")
    print(f"Random 2: {random.random()}")
    print(f"Randint: {random.randint(1, 100)}")
    print("Run again with same seed to get same numbers")

if __name__ == "__main__":
    main()