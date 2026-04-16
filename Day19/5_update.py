#!/usr/bin/env python3
"""UPDATE user email by id"""
import sys, sqlite3

def main():
    if len(sys.argv) < 4:
        print("Usage: python 05_update.py <db_file> <id> <new_email>")
        sys.exit(1)
    db, user_id, email = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    with sqlite3.connect(db) as conn:
        cur = conn.execute("UPDATE users SET email=? WHERE id=?", (email, user_id))
        print(f"Updated {cur.rowcount} rows")

if __name__ == "__main__":
    main()