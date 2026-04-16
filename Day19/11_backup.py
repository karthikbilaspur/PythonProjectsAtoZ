#!/usr/bin/env python3
"""Backup sqlite3 DB using backup API"""
import sys, sqlite3

def main():
    if len(sys.argv) < 3:
        print("Usage: python 11_backup.py <src.db> <dst.db>")
        sys.exit(1)
    src, dst = sys.argv[1], sys.argv[2]
    with sqlite3.connect(src) as s, sqlite3.connect(dst) as d:
        s.backup(d)
    print(f"Backed up {src} to {dst}")

if __name__ == "__main__":
    main()