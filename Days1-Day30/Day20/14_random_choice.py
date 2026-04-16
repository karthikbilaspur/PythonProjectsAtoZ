#!/usr/bin/env python3
"""Random choice with weights"""
import sys, random, json

def main():
    if len(sys.argv) < 2:
        print("Usage: python 14_random_choice.py '<json>'")
        print('Example: \'{"apple": 5, "banana": 2, "cherry": 3}\'')
        sys.exit(1)
    items = json.loads(sys.argv[1])
    choices = list(items.keys())
    weights = list(items.values())
    result = random.choices(choices, weights=weights, k=1)[0]
    print(result)

if __name__ == "__main__":
    main()