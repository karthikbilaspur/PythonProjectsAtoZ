#!/usr/bin/env python3
"""GET with custom User-Agent"""
import sys
from urllib.request import urlopen, Request

def main():
    if len(sys.argv) < 2:
        print("Usage: python 13_user_agent.py <url>")
        sys.exit(1)
    url = sys.argv[1]
    req = Request(url)
    req.add_header('User-Agent', 'Day16-Python-Stdlib/1.0')
    with urlopen(req, timeout=10) as r:
        print(r.read(500).decode('utf-8', errors='replace'))

if __name__ == "__main__":
    main()