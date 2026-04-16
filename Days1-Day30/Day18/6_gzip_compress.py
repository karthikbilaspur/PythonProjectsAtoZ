#!/usr/bin/env python3
"""Compress single file with gzip"""
import sys, gzip, shutil

def main():
    if len(sys.argv) < 2:
        print("Usage: python 06_gzip_compress.py <file>")
        sys.exit(1)
    src = sys.argv[1]
    dst = src + '.gz'
    with open(src, 'rb') as f_in, gzip.open(dst, 'wb') as f_out:
        shutil.copyfileobj(f_in, f_out)
    print(f"Compressed to {dst}")

if __name__ == "__main__":
    main()