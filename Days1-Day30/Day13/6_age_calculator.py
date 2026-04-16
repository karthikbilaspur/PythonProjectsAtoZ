# What it does: Input DOB, output years/months/days old.


#!/usr/bin/env python3
import sys
from datetime import date

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 06_age_calculator.py YYYY-MM-DD")
        sys.exit(1)

    dob = date.fromisoformat(sys.argv[1])
    today = date.today()
    years = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    days = (today - dob.replace(year=today.year)).days
    if days < 0:
        days = (today - dob.replace(year=today.year - 1)).days
    months = days // 30
    days = days % 30
    print(f"Age: {years} years, {months} months, {days} days")

if __name__ == "__main__":
    main()