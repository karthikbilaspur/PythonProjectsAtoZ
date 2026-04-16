#!/usr/bin/env python3
"""Read from shelve"""
import sys, shelve, json

def main():
    if len(sys.argv) < 3:
        print("Usage: python 09_shelve_get.py <db_file> <key>")
        sys.exit(1)
    db, key = sys.argv[1], sys.argv[2]
    with shelve.open(db) as s:
        if key in s:
            print(json.dumps(s[key], indent=2))
        else:
            print("Key not found")

if __name__ == "__main__":
    main()