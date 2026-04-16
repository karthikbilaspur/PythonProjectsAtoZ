#!/usr/bin/env python3
"""WHERE name LIKE %pattern%"""
import sys, sqlite3

def main():
    if len(sys.argv) < 3:
        print("Usage: python 04_search.py <db_file> <pattern>")
        sys.exit(1)
    db, pattern = sys.argv[1], sys.argv[2]
    with sqlite3.connect(db) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute("SELECT * FROM users WHERE name LIKE?", (f"%{pattern}%",))
        for row in cur:
            print(dict(row))

if __name__ == "__main__":
    main()