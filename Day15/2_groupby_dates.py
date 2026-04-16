# What it does: Group log lines by date using itertools.groupby.

#!/usr/bin/env python3
import sys
from itertools import groupby
from pathlib import Path

def get_date(line): return line[:10] # assumes YYYY-MM-DD...

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 02_groupby_dates.py <log.txt>")
        sys.exit(1)

    lines = Path(sys.argv[1]).read_text(encoding='utf-8').splitlines()
    lines.sort() # groupby needs sorted data
    for date, group in groupby(lines, key=get_date):
        print(f"{date}: {len(list(group))} entries")

if __name__ == "__main__":
    main()