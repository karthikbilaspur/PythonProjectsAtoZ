# 01_days_until.py
# What it does: Calculate days until a target date like 2026-12-31.

#!/usr/bin/env python3
import sys
from datetime import date

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 01_days_until.py YYYY-MM-DD")
        sys.exit(1)

    target = date.fromisoformat(sys.argv[1])
    today = date.today()
    delta = target - today
    print(f"{delta.days} days {'until' if delta.days >= 0 else 'since'} {target}")

if __name__ == "__main__":
    main()