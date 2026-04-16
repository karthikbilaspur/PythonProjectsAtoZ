#!/usr/bin/env python3
"""Demo request timeout"""
import sys
from urllib.request import urlopen
from urllib.error import URLError

def main():
    if len(sys.argv) < 3:
        print("Usage: python 12_timeout.py <url> <seconds>")
        sys.exit(1)
    url, seconds = sys.argv[1], float(sys.argv[2])
    try:
        with urlopen(url, timeout=seconds) as r:
            print(f"Success: {r.status}")
    except URLError as e:
        print(f"Timeout or error: {e.reason}")

if __name__ == "__main__":
    main()