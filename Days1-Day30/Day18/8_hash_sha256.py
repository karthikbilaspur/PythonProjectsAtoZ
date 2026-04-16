#!/usr/bin/env python3
"""Calculate SHA256 hash of file"""
import sys, hashlib

def hash_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            h.update(chunk)
    return h.hexdigest()

def main():
    if len(sys.argv) < 2:
        print("Usage: python 08_hash_sha256.py <file>")
        sys.exit(1)
    print(hash_file(sys.argv[1]))

if __name__ == "__main__":
    main()