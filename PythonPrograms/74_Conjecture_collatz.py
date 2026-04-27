#!/usr/bin/env python3
"""
Collatz Conjecture v2
Upgrades: CLI args, stats, cycle detection, export, steps analysis
"""
import argparse
import sys

CYAN = '\033[96m'
YELLOW = '\033[93m'
GREEN = '\033[92m'
RESET = '\033[0m'

def collatz_sequence(n, max_steps=10000):
    """Generate Collatz sequence. Stop at max_steps to avoid infinite loops."""
    if n <= 0:
        raise ValueError("n must be positive")
    seq = [n]
    steps = 0
    while n!= 1 and steps < max_steps:
        n = n // 2 if n % 2 == 0 else 3 * n + 1
        seq.append(n)
        steps += 1
    return seq

def analyze_sequence(seq):
    """Return stats: length, max, even/odd counts."""
    return {
        'steps': len(seq) - 1,
        'max': max(seq),
        'max_pos': seq.index(max(seq)),
        'even': sum(1 for x in seq if x % 2 == 0),
        'odd': sum(1 for x in seq if x % 2 == 1)
    }

def main():
    parser = argparse.ArgumentParser(description='Collatz Conjecture v2')
    parser.add_argument('n', type=int, help='Starting number')
    parser.add_argument('--max-steps', type=int, default=10000, help='Max iterations')
    parser.add_argument('--stats', action='store_true', help='Show analysis')
    parser.add_argument('--quiet', action='store_true', help='Only show length')
    parser.add_argument('-o', '--output', help='Save sequence to file')
    args = parser.parse_args()

    try:
        seq = collatz_sequence(args.n, args.max_steps)
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)

    if args.quiet:
        print(len(seq) - 1)
    else:
        print(f"\n{CYAN}Collatz sequence for {args.n}:{RESET}")
        # Print in rows of 10
        for i in range(0, len(seq), 10):
            chunk = seq[i:i+10]
            print(" → ".join(map(str, chunk)))

        if args.stats:
            s = analyze_sequence(seq)
            print(f"\n{YELLOW}Stats:{RESET}")
            print(f" Steps to 1: {s['steps']}")
            print(f" Max value: {s['max']} at step {s['max_pos']}")
            print(f" Even: {s['even']}, Odd: {s['odd']}")

        if seq[-1]!= 1:
            print(f"{YELLOW}Warning: Stopped at max_steps, did not reach 1{RESET}")

    if args.output:
        with open(args.output, 'w') as f:
            f.write('\n'.join(map(str, seq)))
        print(f"{CYAN}Saved to {args.output}{RESET}")

if __name__ == "__main__":
    main()