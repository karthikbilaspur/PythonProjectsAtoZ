#!/usr/bin/env python3
"""Download file"""
import sys, shutil
from urllib.request import urlopen

def main():
    if len(sys.argv) < 3:
        print("Usage: python 06_download.py <url> <filename>")
        sys.exit(1)
    url, filename = sys.argv[1], sys.argv[2]
    with urlopen(url, timeout=30) as r, open(filename, 'wb') as f:
        shutil.copyfileobj(r, f)
    print(f"Saved to {filename}")

if __name__ == "__main__":
    main()