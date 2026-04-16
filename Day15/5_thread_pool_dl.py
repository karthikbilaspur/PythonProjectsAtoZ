# What it does: Download URLs in parallel with concurrent.futures.ThreadPoolExecutor.


#!/usr/bin/env python3
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

def fetch(url):
    try:
        with urllib.request.urlopen(url, timeout=5) as r:
            return len(r.read())
    except Exception as e:
        return f"Error: {e}"

def main():
    urls = Path(sys.argv[1]).read_text().splitlines() if len(sys.argv) > 1 else ["https://example.com"]
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=5) as ex:
        results = list(ex.map(fetch, urls))
    for url, res in zip(urls, results):
        print(f"{url}: {res} bytes")
    print(f"Total: {time.perf_counter()-start:.2f}s")

if __name__ == "__main__":
    main()