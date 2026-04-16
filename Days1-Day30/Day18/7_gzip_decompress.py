#!/usr/bin/env python3
"""Decompress.gz file"""
import sys, gzip, shutil

def main():
    if len(sys.argv) < 2:
        print("Usage: python 07_gzip_decompress.py <file.gz>")
        sys.exit(1)
    src = sys.argv[1]
    dst = src.removesuffix('.gz')
    with gzip.open(src, 'rb') as f_in, open(dst, 'wb') as f_out:
        shutil.copyfileobj(f_in, f_out)
    print(f"Decompressed to {dst}")

if __name__ == "__main__":
    main()