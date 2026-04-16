#!/usr/bin/env python3
"""Return HTTP status code"""
import sys
from urllib.request import urlopen
from urllib.error import HTTPError

def main():
    if len(sys.argv) < 2:
        print("Usage: python 03_status.py <url>")
        sys.exit(1)
    url = sys.argv[1]
    try:
        with urlopen(url, timeout=10) as r:
            print(f"{r.status} {r.reason}")
    except HTTPError as e:
        print(f"{e.code} {e.reason}")

if __name__ == "__main__":
    main()