#!/usr/bin/env python3
"""DELETE user by id"""
import sys, sqlite3

def main():
    if len(sys.argv) < 3:
        print("Usage: python 06_delete.py <db_file> <id>")
        sys.exit(1)
    db, user_id = sys.argv[1], int(sys.argv[2])
    with sqlite3.connect(db) as conn:
        cur = conn.execute("DELETE FROM users WHERE id=?", (user_id,))
        print(f"Deleted {cur.rowcount} rows")

if __name__ == "__main__":
    main()