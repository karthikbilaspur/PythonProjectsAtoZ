#!/usr/bin/env python3
"""Tables, row counts, schema"""
import sys, sqlite3

def main():
    if len(sys.argv) < 2:
        print("Usage: python 10_db_info.py <db_file>")
        sys.exit(1)
    db = sys.argv[1]
    with sqlite3.connect(db) as conn:
        tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        for (table,) in tables:
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"Table: {table}, Rows: {count}")

if __name__ == "__main__":
    main()