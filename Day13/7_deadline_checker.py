# What it does: Warn if a date is within 7 days from today.

#!/usr/bin/env python3
import sys
from datetime import date, timedelta

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 07_deadline_checker.py YYYY-MM-DD")
        sys.exit(1)

    deadline = date.fromisoformat(sys.argv[1])
    today = date.today()
    diff = (deadline - today).days

    if diff < 0:
        print(f"Overdue by {-diff} days")
    elif diff <= 7:
        print(f"Warning: deadline in {diff} days")
    else:
        print(f"Deadline in {diff} days")

if __name__ == "__main__":
    main()