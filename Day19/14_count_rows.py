#!/usr/bin/env python3
"""Count rows with optional WHERE"""
import sys, sqlite3

def main():
    if len(sys.argv) < 3:
        print("Usage: python 14_count_rows.py <db_file> <table> [where_clause]")
        sys.exit(1)
    db, table = sys.argv[1], sys.argv[2]
    where = sys.argv[3] if len(sys.argv) > 3 else "1=1"
    with sqlite3.connect(db) as conn:
        count = conn.execute(f"SELECT COUNT(*) FROM {table} WHERE {where}").fetchone()[0]
        print(count)

if __name__ == "__main__":
    main()