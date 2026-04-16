#!/usr/bin/env python3
"""Day 20 Runner: demos math/stats/random tools"""
import subprocess, sys, tempfile
from pathlib import Path

def setup():
    tmp = Path(tempfile.mkdtemp())
    (tmp / "nums.txt").write_text("10\n20\n20\n30\n40\n50\n60\n")
    (tmp / "data.csv").write_text("x,y\n1,2\n2,4\n3,5\n4,4\n5,5\n")
    (tmp / "names.txt").write_text("alice\nbob\ncharlie\ndiana\n")
    return tmp

def main():
    print("Day 20: Math, Stats & Random\n")
    tmp = setup()
    print(f"Demo files: {tmp}")

    tests = [
        (["python", "01_stats_basic.py", str(tmp/"nums.txt")], "Stats basic"),
        (["python", "02_histogram.py", str(tmp/"nums.txt")], "Histogram"),
        (["python", "04_money_decimal.py", "0.1", "0.2"], "Decimal vs float"),
        (["python", "05_fraction.py", "0.75"], "Fraction"),
        (["python", "06_dice_roll.py", "2d6", "--seed", "42"], "Dice roll"),
        (["python", "08_password.py", "12"], "Password"),
        (["python", "12_mean_median_mode.py", str(tmp/"nums.txt")], "Mean/median/mode"),
        (["python", "15_seed_demo.py", "123"], "Seed demo"),
    ]

    for cmd, desc in tests:
        print(f"\n=== {desc} ===")
        subprocess.run(cmd)

if __name__ == "__main__":
    main()