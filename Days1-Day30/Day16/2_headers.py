#!/usr/bin/env python3
"""Show response headers"""
import sys
from urllib.request import urlopen

def main():
    if len(sys.argv) < 2:
        print("Usage: python 02_headers.py <url>")
        sys.exit(1)
    url = sys.argv[1]
    with urlopen(url, timeout=10) as r:
        for k, v in r.headers.items():
            print(f"{k}: {v}")

if __name__ == "__main__":
    main()