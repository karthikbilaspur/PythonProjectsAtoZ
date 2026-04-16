#!/usr/bin/env python3
"""Compare two files via SHA256"""
import sys, hashlib

def hash_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            h.update(chunk)
    return h.hexdigest()

def main():
    if len(sys.argv) < 3:
        print("Usage: python 09_hash_compare.py <file1> <file2>")
        sys.exit(1)
    h1, h2 = hash_file(sys.argv[1]), hash_file(sys.argv[2])
    print(f"{sys.argv[1]}: {h1}")
    print(f"{sys.argv[2]}: {h2}")
    print("Match" if h1 == h2 else "Different")

if __name__ == "__main__":
    main()