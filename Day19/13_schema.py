#!/usr/bin/env python3
"""Show CREATE statement for table"""
import sys, sqlite3

def main():
    if len(sys.argv) < 3:
        print("Usage: python 13_schema.py <db_file> <table>")
        sys.exit(1)
    db, table = sys.argv[1], sys.argv[2]
    with sqlite3.connect(db) as conn:
        sql = conn.execute("SELECT sql FROM sqlite_master WHERE name=?", (table,)).fetchone()
        print(sql[0] if sql else "Table not found")

if __name__ == "__main__":
    main()