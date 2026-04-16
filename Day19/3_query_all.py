#!/usr/bin/env python3
"""SELECT * from users"""
import sys, sqlite3

def main():
    if len(sys.argv) < 2:
        print("Usage: python 03_query_all.py <db_file>")
        sys.exit(1)
    db = sys.argv[1]
    with sqlite3.connect(db) as conn:
        conn.row_factory = sqlite3.Row
        for row in conn.execute("SELECT * FROM users ORDER BY id"):
            print(dict(row))

if __name__ == "__main__":
    main()