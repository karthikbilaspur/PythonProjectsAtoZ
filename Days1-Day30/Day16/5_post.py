#!/usr/bin/env python3
"""POST form data. Format: key1=val1&key2=val2"""
import sys
from urllib.request import urlopen, Request

def main():
    if len(sys.argv) < 3:
        print("Usage: python 05_post.py <url> <data>")
        sys.exit(1)
    url, data_str = sys.argv[1], sys.argv[2]
    data = data_str.encode('utf-8')
    req = Request(url, data=data, method='POST')
    req.add_header('Content-Type', 'application/x-www-form-urlencoded')
    with urlopen(req, timeout=10) as r:
        print(r.read().decode('utf-8', errors='replace'))

if __name__ == "__main__":
    main()