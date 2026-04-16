#!/usr/bin/env python3
"""Break URL into parts"""
import sys
from urllib.parse import urlparse

def main():
    if len(sys.argv) < 2:
        print("Usage: python 07_url_parse.py <url>")
        sys.exit(1)
    p = urlparse(sys.argv[1])
    print(f"scheme: {p.scheme}")
    print(f"netloc: {p.netloc}")
    print(f"path: {p.path}")
    print(f"params: {p.params}")
    print(f"query: {p.query}")
    print(f"fragment: {p.fragment}")

if __name__ == "__main__":
    main()