#!/usr/bin/env python3
"""Roll NdM dice with optional seed"""
import sys, random, argparse

def parse_dice(spec):
    n, m = spec.lower().split('d')
    return int(n), int(m)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dice", help="Format: NdM, e.g. 2d6")
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()

    if args.seed is not None:
        random.seed(args.seed)

    n, m = parse_dice(args.dice)
    rolls = [random.randint(1, m) for _ in range(n)]
    print(f"Rolls: {rolls}")
    print(f"Total: {sum(rolls)}")

if __name__ == "__main__":
    main()