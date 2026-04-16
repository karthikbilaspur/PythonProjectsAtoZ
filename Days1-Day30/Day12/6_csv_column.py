#What it does: Extract one column from CSV and save as .txt.

#!/usr/bin/env python3
import csv
import sys
from pathlib import Path

def main():
    if len(sys.argv)!= 3:
        print("Usage: python 06_csv_column.py <file.csv> <column_name>")
        sys.exit(1)

    csv_path, col = Path(sys.argv[1]), sys.argv[2]
    with csv_path.open(encoding='utf-8') as f:
        reader = csv.DictReader(f)
        values = [row[col] for row in reader]

    out_path = csv_path.with_suffix(f'.{col}.txt')
    out_path.write_text("\n".join(values), encoding='utf-8')
    print(f"Wrote {len(values)} lines to {out_path}")

if __name__ == "__main__":
    main()