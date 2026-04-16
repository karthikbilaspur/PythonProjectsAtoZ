#!/usr/bin/env python3
"""GET JSON + pretty print"""
import sys, json
from urllib.request import urlopen

def main():
    if len(sys.argv) < 2:
        print("Usage: python 04_json_api.py <url>")
        sys.exit(1)
    url = sys.argv[1]
    with urlopen(url, timeout=10) as r:
        data = json.loads(r.read().decode('utf-8'))
        print(json.dumps(data, indent=2))

if __name__ == "__main__":
    main()