#!/usr/bin/env python3
"""Build query string from dict"""
from urllib.parse import urlencode

def main():
    params = {'q': 'python stdlib', 'page': 2}
    query = urlencode(params)
    print(f"https://example.com/search?{query}")

if __name__ == "__main__":
    main()