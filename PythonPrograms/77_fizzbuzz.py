#!/usr/bin/env python3
"""
FizzBuzz v2
Upgrades: CLI args, custom rules, range, export
"""
import argparse

CYAN = '\033[96m'
YELLOW = '\033[93m'
GREEN = '\033[92m'
RESET = '\033[0m'

def fizzbuzz_range(start, end, rules):
    """Generic FizzBuzz with custom rules."""
    result = []
    for i in range(start, end + 1):
        output = ""
        for divisor, word in sorted(rules.items()):
            if i % divisor == 0:
                output += word
        result.append(output or str(i))
    return result

def main():
    parser = argparse.ArgumentParser(description='FizzBuzz v2')
    parser.add_argument('-s', '--start', type=int, default=1, help='Start number')
    parser.add_argument('-e', '--end', type=int, default=100, help='End number')
    parser.add_argument('--fizz', type=int, default=3, help='Fizz divisor')
    parser.add_argument('--buzz', type=int, default=5, help='Buzz divisor')
    parser.add_argument('--bang', type=int, help='Add third rule')
    parser.add_argument('-o', '--output', help='Save to file')
    parser.add_argument('--no-color', action='store_true', help='Disable colors')
    args = parser.parse_args()

    rules = {args.fizz: 'Fizz', args.buzz: 'Buzz'}
    if args.bang:
        rules[args.bang] = 'Bang'

    results = fizzbuzz_range(args.start, args.end, rules)

    for i, val in enumerate(results, args.start):
        if args.no_color:
            print(val)
        else:
            if val.isdigit():
                print(val)
            elif 'Fizz' in val and 'Buzz' in val:
                print(f"{CYAN}{val}{RESET}")
            elif 'Fizz' in val:
                print(f"{YELLOW}{val}{RESET}")
            elif 'Buzz' in val:
                print(f"{GREEN}{val}{RESET}")
            else:
                print(val)

    if args.output:
        with open(args.output, 'w') as f:
            f.write('\n'.join(results))
        print(f"\n{CYAN}Saved to {args.output}{RESET}")

if __name__ == "__main__":
    main()