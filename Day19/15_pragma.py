#!/usr/bin/env python3
"""Run PRAGMA commands: table_info, foreign_keys, etc"""
import sys, sqlite3

def main():
    if len(sys.argv) < 3:
        print("Usage: python 15_pragma.py <db_file> <pragma_name> [table]")
        sys.exit(1)
    db, pragma = sys.argv[1], sys.argv[2]
    arg = sys.argv[3] if len(sys.argv) > 3 else ""
    query = f"PRAGMA {pragma}({arg})" if arg else f"PRAGMA {pragma}"
    with sqlite3.connect(db) as conn:
        for row in conn.execute(query):
            print(row)

if __name__ == "__main__":
    main()
    