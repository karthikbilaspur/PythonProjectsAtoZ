#!/usr/bin/env python3
"""Find duplicate files by SHA256"""
import sys, hashlib
from pathlib import Path
from collections import defaultdict

def hash_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            h.update(chunk)
    return h.hexdigest()

def main():
    if len(sys.argv) < 2:
        print("Usage: python 14_find_dupes.py <folder>")
        sys.exit(1)
    hashes = defaultdict(list)
    for file in Path(sys.argv[1]).rglob('*'):
        if file.is_file():
            hashes[hash_file(file)].append(file)

    for h, files in hashes.items():
        if len(files) > 1:
            print(f"Duplicate hash {h[:12]}:")
            for f in files:
                print(f" {f}")

if __name__ == "__main__":
    main()