#!/usr/bin/env python3
"""Demo transaction: commit or rollback"""
import sys, sqlite3

def main():
    if len(sys.argv) < 2:
        print("Usage: python 12_transaction.py <db_file>")
        sys.exit(1)
    db = sys.argv[1]
    try:
        with sqlite3.connect(db) as conn:
            conn.execute("INSERT INTO users (name, email) VALUES ('alice', 'a@x.com')")
            conn.execute("INSERT INTO users (name, email) VALUES ('bob', 'a@x.com')") # dup email
            print("Committed")
    except sqlite3.IntegrityError as e:
        print(f"Rollback: {e}")

if __name__ == "__main__":
    main()