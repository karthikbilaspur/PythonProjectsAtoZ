#!/usr/bin/env python3
"""
Monte Carlo Pi Estimator v2
Upgrades: CLI args, live convergence, multiple runs, error analysis
"""
import argparse
import random
import math

CYAN = '\033[96m'
GREEN = '\033[92m'
YELLOW = '\033[93m'
RESET = '\033[0m'

def estimate_pi(points, seed=None):
    """Run Monte Carlo simulation."""
    if seed is not None:
        random.seed(seed)
    inside = 0
    for _ in range(points):
        x, y = random.uniform(-1, 1), random.uniform(-1, 1)
        if x*x + y*y <= 1:
            inside += 1
    return 4 * inside / points

def run_with_convergence(points, show_every):
    """Show estimate converging as points increase."""
    inside = 0
    for i in range(1, points + 1):
        x, y = random.uniform(-1, 1), random.uniform(-1, 1)
        if x*x + y*y <= 1:
            inside += 1
        if i % show_every == 0 or i == points:
            pi_est = 4 * inside / i
            error = abs(pi_est - math.pi)
            print(f"Points: {i:10,} | π ≈ {pi_est:.8f} | Error: {error:.8f}")

def main():
    parser = argparse.ArgumentParser(description='Monte Carlo Pi Estimator v2')
    parser.add_argument('-n', '--points', type=int, default=1000000, help='Number of points')
    parser.add_argument('-r', '--runs', type=int, default=1, help='Multiple runs for avg')
    parser.add_argument('--show', type=int, metavar='N', help='Show convergence every N points')
    parser.add_argument('--seed', type=int, help='Random seed for reproducibility')
    args = parser.parse_args()

    if args.points <= 0:
        print("Error: points must be positive")
        return

    print(f"{CYAN}Monte Carlo Pi Estimation{RESET}")
    print(f"Points per run: {args.points:,}")
    if args.runs > 1:
        print(f"Runs: {args.runs}")

    if args.show:
        run_with_convergence(args.points, args.show)
    else:
        results = []
        for i in range(args.runs):
            seed = args.seed + i if args.seed else None
            pi_est = estimate_pi(args.points, seed)
            results.append(pi_est)
            if args.runs > 1:
                print(f"Run {i+1}: π ≈ {pi_est:.8f}")

        avg = sum(results) / len(results)
        error = abs(avg - math.pi)
        print(f"\n{GREEN}Final Estimate: π ≈ {avg:.8f}{RESET}")
        print(f"Actual π: {math.pi:.8f}")
        print(f"{YELLOW}Error: {error:.8f} ({error/math.pi*100:.6f}%){RESET}")

if __name__ == "__main__":
    main()