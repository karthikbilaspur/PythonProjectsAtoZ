#What it does: Convert data.csv to data.json using headers as keys.

#!/usr/bin/env python3
import csv
import json
import sys
from pathlib import Path

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 02_csv_to_json.py <file.csv>")
        sys.exit(1)

    csv_path = Path(sys.argv[1])
    with csv_path.open(encoding='utf-8') as f:
        rows = list(csv.DictReader(f))

    out_path = csv_path.with_suffix('.json')
    out_path.write_text(json.dumps(rows, indent=2), encoding='utf-8')
    print(f"Wrote {len(rows)} rows to {out_path}")

if __name__ == "__main__":
    main()