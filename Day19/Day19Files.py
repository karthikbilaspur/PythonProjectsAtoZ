#!/usr/bin/env python3
"""Day 19 Runner: demos all database tools"""
import subprocess, sys, tempfile, os
from pathlib import Path

def setup():
    tmp = Path(tempfile.mkdtemp())
    db = tmp / "app.db"
    subprocess.run([sys.executable, "01_init_db.py", str(db)], check=True)
    subprocess.run([sys.executable, "02_insert.py", str(db), "ash", "ash@mail.com"], check=True)
    subprocess.run([sys.executable, "02_insert.py", str(db), "bob", "bob@mail.com"], check=True)
    return tmp, db

def main():
    print("Day 19: Databases & Persistence\n")
    tmp, db = setup()
    print(f"Demo DB: {db}")

    tests = [
        (["python", "03_query_all.py", str(db)], "Query all"),
        (["python", "04_search.py", str(db), "as"], "Search"),
        (["python", "10_db_info.py", str(db)], "DB info"),
        (["python", "08_shelve_set.py", str(tmp/"cache.db"), "user1", '{"score": 100}'], "Shelve set"),
        (["python", "09_shelve_get.py", str(tmp/"cache.db"), "user1"], "Shelve get"),
    ]

    for cmd, desc in tests:
        print(f"\n=== {desc} ===")
        subprocess.run(cmd)

if __name__ == "__main__":
    main()