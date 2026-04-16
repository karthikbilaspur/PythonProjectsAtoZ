#  What it does: Tell you what weekday any date was.

#!/usr/bin/env python3
import sys
from datetime import date

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 09_weekday_finder.py YYYY-MM-DD")
        sys.exit(1)

    d = date.fromisoformat(sys.argv[1])
    print(f"{d} was a {d.strftime('%A')}")

if __name__ == "__main__":
    main()