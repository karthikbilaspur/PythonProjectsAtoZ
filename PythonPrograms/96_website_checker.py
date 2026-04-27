#!/usr/bin/env python3
"""
Website Status Checker
Checks if URLs return 200 OK and shows status, response time, and errors.
Usage: python site_checker.py
"""

import requests
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse

# Add your sites here - with or without https://
SITES = [
    "google.com",
    "github.com", 
    "stackoverflow.com",
    "https://example.com",
    "https://httpstat.us/404",  # example that won't be 200
]

TIMEOUT = 8  # seconds
MAX_WORKERS = 10  # concurrent checks

def normalize_url(url):
    """Add https:// if missing"""
    if not url.startswith(("http://", "https://")):
        return "https://" + url
    return url

def check_site(url):
    """Check single site and return result dict"""
    url = normalize_url(url)
    start = time.time()
    result = {
        "url": url,
        "status_code": None,
        "status_text": "",
        "ok": False,
        "response_ms": None,
        "error": None
    }
    
    try:
        r = requests.get(url, timeout=TIMEOUT, allow_redirects=True)
        result["status_code"] = r.status_code
        result["status_text"] = r.reason
        result["ok"] = r.status_code == 200
        result["response_ms"] = round((time.time() - start) * 1000)
        # Handle redirects: 200 after redirect still counts as OK
        if r.history and r.status_code == 200:
            result["status_text"] = f"200 OK via {r.status_code} redirect"
    except requests.exceptions.Timeout:
        result["error"] = "Timeout"
    except requests.exceptions.ConnectionError:
        result["error"] = "Connection Error"
    except requests.exceptions.RequestException as e:
        result["error"] = str(e)
    
    return result

def main():
    print(f"Checking {len(SITES)} sites with {TIMEOUT}s timeout...\n")
    
    results = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_to_url = {executor.submit(check_site, site): site for site in SITES}
        for future in as_completed(future_to_url):
            results.append(future.result())
    
    # Sort by original order
    site_order = {normalize_url(s): i for i, s in enumerate(SITES)}
    results.sort(key=lambda x: site_order.get(x["url"], 999))
    
    # Print table
    print(f"{'URL':<40} {'STATUS':<20} {'TIME':<8} {'RESULT'}")
    print("-" * 80)
    
    ok_count = 0
    for r in results:
        url = r["url"]
        if r["error"]:
            status = f"ERROR"
            time_str = "-"
            result_str = r["error"]
        else:
            status = f"{r['status_code']} {r['status_text']}"
            time_str = f"{r['response_ms']}ms"
            result_str = "✓ 200 OK" if r["ok"] else "✗ Not 200"
            if r["ok"]:
                ok_count += 1
        
        print(f"{url:<40} {status:<20} {time_str:<8} {result_str}")
    
    print("-" * 80)
    print(f"Summary: {ok_count}/{len(SITES)} sites returned 200 OK")

if __name__ == "__main__":
    main()