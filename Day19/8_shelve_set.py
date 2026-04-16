#!/usr/bin/env python3
"""shelve[key] = dict"""
import sys, shelve, json

def main():
    if len(sys.argv) < 4:
        print("Usage: python 08_shelve_set.py <db_file> <key> <json_value>")
        sys.exit(1)
    db, key, val = sys.argv[1], sys.argv[2], sys.argv[3]
    with shelve.open(db) as s:
        s[key] = json.loads(val)
    print(f"Set {key}")

if __name__ == "__main__":
    main()