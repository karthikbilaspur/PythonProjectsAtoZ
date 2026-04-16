#!/usr/bin/env python3
"""Create users table in sqlite3"""
import sys, sqlite3

def main():
    if len(sys.argv) < 2:
        print("Usage: python 01_init_db.py <db_file>")
        sys.exit(1)
    db = sys.argv[1]
    with sqlite3.connect(db) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
    print(f"Initialized {db}")

if __name__ == "__main__":
    main()