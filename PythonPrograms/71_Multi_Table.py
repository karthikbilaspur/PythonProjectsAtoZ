#!/usr/bin/env python3
"""
Multiplication Table Generator v2
Upgrades: CLI args, CSV export, quiz mode, grid format
"""
import argparse
import csv
import random

CYAN = '\033[96m'
RESET = '\033[0m'

def generate_table(n, up_to=12):
    return [(i, n * i) for i in range(1, up_to + 1)]

def quiz_mode(n, questions=10):
    score = 0
    print(f"{CYAN}Quiz: Table of {n} - {questions} questions{RESET}\n")
    for i in range(questions):
        mult = random.randint(1, 12)
        try:
            ans = int(input(f"{n} × {mult} = "))
            if ans == n * mult:
                print("✓ Correct!\n")
                score += 1
            else:
                print(f"✗ Wrong. Answer: {n * mult}\n")
        except ValueError:
            print(f"✗ Invalid. Answer: {n * mult}\n")
    print(f"Score: {score}/{questions}")

def save_csv(filename, start, end, up_to):
    with open(filename, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['×'] + list(range(start, end + 1)))
        for i in range(1, up_to + 1):
            writer.writerow([i] + [i * j for j in range(start, end + 1)])
    print(f"{CYAN}Saved to {filename}{RESET}")

def main():
    parser = argparse.ArgumentParser(description='Multiplication Table v2')
    parser.add_argument('-n', '--number', type=int, help='Single table')
    parser.add_argument('-r', '--range', nargs=2, type=int, metavar=('START', 'END'))
    parser.add_argument('-u', '--up-to', type=int, default=12, help='Multiply up to')
    parser.add_argument('-o', '--output', help='Save to CSV')
    parser.add_argument('--quiz', action='store_true', help='Quiz mode')
    args = parser.parse_args()

    if not args.number and not args.range:
        args.number = int(input("Enter number: "))

    if args.quiz:
        quiz_mode(args.number or args.range[0])
        return

    if args.number:
        table = generate_table(args.number, args.up_to)
        print(f"\n{CYAN}Table of {args.number}{RESET}")
        for i, res in table:
            print(f"{args.number} × {i:2} = {res}")

    if args.range:
        s, e = args.range
        if e - s > 15:
            print("Range too large! Max 15")
            return
        print(f"\n{CYAN}Tables {s} to {e}{RESET}")
        print("× |", end="")
        for j in range(s, e + 1):
            print(f"{j:4}", end="")
        print("\n" + "-" * (3 + 4 * (e - s + 1)))
        for i in range(1, args.up_to + 1):
            print(f"{i:2}|", end="")
            for j in range(s, e + 1):
                print(f"{i*j:4}", end="")
            print()

        if args.output:
            save_csv(args.output, s, e, args.up_to)

if __name__ == "__main__":
    main()