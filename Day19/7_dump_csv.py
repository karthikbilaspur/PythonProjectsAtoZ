#!/usr/bin/env python3
"""Export table to CSV"""
import sys, sqlite3, csv

def main():
    if len(sys.argv) < 4:
        print("Usage: python 07_dump_csv.py <db_file> <table> <out.csv>")
        sys.exit(1)
    db, table, out = sys.argv[1], sys.argv[2], sys.argv[3]
    with sqlite3.connect(db) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(f"SELECT * FROM {table}")
        rows = cur.fetchall()
        if not rows:
            print("No data")
            return
        with open(out, 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=rows[0].keys())
            w.writeheader()
            w.writerows([dict(r) for r in rows])
    print(f"Wrote {len(rows)} rows to {out}")

if __name__ == "__main__":
    main()