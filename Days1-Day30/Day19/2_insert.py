#!/usr/bin/env python3
"""Insert user into sqlite"""
import sys, sqlite3

def main():
    if len(sys.argv) < 4:
        print("Usage: python 02_insert.py <db_file> <name> <email>")
        sys.exit(1)
    db, name, email = sys.argv[1], sys.argv[2], sys.argv[3]
    with sqlite3.connect(db) as conn:
        cur = conn.execute("INSERT INTO users (name, email) VALUES (?,?)", (name, email))
        print(f"Inserted id={cur.lastrowid}")

if __name__ == "__main__":
    main()