#!/usr/bin/env python3
"""HEAD request headers only"""
import sys
from urllib.request import urlopen, Request

def main():
    if len(sys.argv) < 2:
        print("Usage: python 14_head.py <url>")
        sys.exit(1)
    url = sys.argv[1]
    req = Request(url, method='HEAD')
    with urlopen(req, timeout=10) as r:
        print(f"{r.status} {r.reason}")
        for k, v in r.headers.items():
            print(f"{k}: {v}")

if __name__ == "__main__":
    main()