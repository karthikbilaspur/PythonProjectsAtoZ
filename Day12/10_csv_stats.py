#  What it does: Count rows, columns, blank cells in CSV.

#!/usr/bin/env python3
import csv
import sys
from pathlib import Path

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 10_csv_stats.py <file.csv>")
        sys.exit(1)

    with Path(sys.argv[1]).open(encoding='utf-8') as f:
        reader = list(csv.reader(f))

    rows = len(reader) - 1 # exclude header
    cols = len(reader[0]) if reader else 0
    blanks = sum(1 for row in reader for cell in row if cell == "")

    print(f"Rows: {rows}")
    print(f"Columns: {cols}")
    print(f"Blank cells: {blanks}")

if __name__ == "__main__":
    main()