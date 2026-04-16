"""
Day 10 Program 1: Your Own Module + __name__ guard + CLI args
Explanation: This file is a reusable module. roll() can be imported by other files.
The __name__ == "__main__" block runs only when you do `python dice.py`.
We use sys.argv to read command line args like `python dice.py 20 3` to roll 3d20.
This pattern lets one file be both a library and a script.
"""
import random
import sys

def roll(sides=6, count=1):
    # Validate input to make module robust
    if sides < 2:
        raise ValueError("Dice must have at least 2 sides")
    if count < 1:
        raise ValueError("Must roll at least once")
    # Generate list of rolls using list comprehension
    results = [random.randint(1, sides) for _ in range(count)]
    return results

def advantage_roll():
    # Common D&D rule: roll 2d20, take higher
    rolls = roll(20, 2)
    return max(rolls), rolls

def disadvantage_roll():
    # Roll 2d20, take lower
    rolls = roll(20, 2)
    return min(rolls), rolls

if __name__ == "__main__":
    # If run directly, act as CLI tool
    args = sys.argv[1:] # Skip script name
    if len(args) == 0:
        print(f"Roll 1d6: {roll()}")
    elif len(args) == 1:
        sides = int(args[0])
        print(f"Roll 1d{sides}: {roll(sides)}")
    elif len(args) == 2:
        sides, count = map(int, args)
        result = roll(sides, count)
        print(f"Roll {count}d{sides}: {result} Total: {sum(result)}")
    elif args[0] == "adv":
        val, rolls = advantage_roll()
        print(f"Advantage roll: {rolls} -> {val}")