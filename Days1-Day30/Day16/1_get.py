#!/usr/bin/env python3
"""GET request and print body"""
import sys
from urllib.request import urlopen

def main():
    if len(sys.argv) < 2:
        print("Usage: python 01_get.py <url>")
        sys.exit(1)
    url = sys.argv[1]
    with urlopen(url, timeout=10) as r:
        print(r.read().decode('utf-8', errors='replace'))

if __name__ == "__main__":
    main()