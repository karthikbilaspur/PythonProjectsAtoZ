#!/usr/bin/env python3
"""
Website Comparison Tool
Compares multiple sites on status, speed, size, headers, and tech signals.
Usage: python site_compare.py
"""

import requests
import time
import ssl
import socket
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed

# Add sites to compare - with or without https://
SITES = [
    "google.com",
    "github.com",
    "stackoverflow.com",
    "vercel.com"
]

TIMEOUT = 10 # seconds
MAX_WORKERS = 8

def normalize_url(url):
    if not url.startswith(("http://", "https://")):
        return "https://" + url
    return url

def check_ssl(domain):
    """Check SSL cert expiry days"""
    try:
        context = ssl.create_default_context()
        with socket.create_connection((domain, 443), timeout=5) as sock:
            with context.wrap_socket(sock, server_hostname=domain) as ssock:
                cert = ssock.getpeercert()
                expires = ssl.cert_time_to_seconds(cert['notAfter'])
                days_left = int((expires - time.time()) / 86400)
                return f"{days_left}d left"
    except:
        return "N/A"

def compare_site(url):
    url = normalize_url(url)
    parsed = urlparse(url)
    domain = parsed.netloc

    result = {
        "url": url,
        "domain": domain,
        "status": "Error",
        "time_ms": None,
        "size_kb": None,
        "server": "-",
        "powered_by": "-",
        "ssl": "-",
        "redirects": 0
    }

    start = time.time()
    try:
        r = requests.get(url, timeout=TIMEOUT, allow_redirects=True, headers={
            "User-Agent": "Mozilla/5.0 SiteCompare/1.0"
        })

        result["time_ms"] = round((time.time() - start) * 1000)
        result["status"] = f"{r.status_code} {r.reason}"
        result["size_kb"] = round(len(r.content) / 1024, 1)
        result["redirects"] = len(r.history)

        # Key headers
        headers = {k.lower(): v for k, v in r.headers.items()}
        result["server"] = headers.get("server", "-").split("/")[0]

        powered = headers.get("x-powered-by", "-")
        if powered!= "-":
            result["powered_by"] = powered.split("/")[0]

        # Check for common tech
        if "cloudflare" in str(headers):
            result["powered_by"] = "Cloudflare"
        elif "vercel" in str(headers):
            result["powered_by"] = "Vercel"
        elif "_next" in r.text[:5000]:
            result["powered_by"] = "Next.js"

        # SSL check only for https
        if parsed.scheme == "https":
            result["ssl"] = check_ssl(domain)

    except requests.exceptions.Timeout:
        result["status"] = "Timeout"
    except requests.exceptions.ConnectionError:
        result["status"] = "Connection Error"
    except Exception as e:
        result["status"] = f"Error: {type(e).__name__}"

    return result

def main():
    print(f"Comparing {len(SITES)} sites...\n")

    results = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(compare_site, site): site for site in SITES}
        for future in as_completed(futures):
            results.append(future.result())

    # Sort by original order
    order = {normalize_url(s): i for i, s in enumerate(SITES)}
    results.sort(key=lambda x: order.get(x["url"], 999))

    # Print comparison table
    headers = ["Domain", "Status", "Time", "Size", "Server", "Tech/CDN", "SSL", "Redirects"]
    print(f"{headers[0]:<20} {headers[1]:<15} {headers[2]:<8} {headers[3]:<8} {headers[4]:<12} {headers[5]:<12} {headers[6]:<10} {headers[7]}")
    print("-" * 110)

    for r in results:
        time_str = f"{r['time_ms']}ms" if r['time_ms'] else "-"
        size_str = f"{r['size_kb']}KB" if r['size_kb'] else "-"
        ssl_str = r['ssl'] if r['ssl'] else "-"

        print(f"{r['domain']:<20} {r['status']:<15} {time_str:<8} {size_str:<8} "
              f"{r['server']:<12} {r['powered_by']:<12} {ssl_str:<10} {r['redirects']}")

    print("-" * 110)

    # Winner highlights
    valid = [r for r in results if r['time_ms']]
    if valid:
        fastest = min(valid, key=lambda x: x['time_ms'])
        smallest = min(valid, key=lambda x: x['size_kb'] if x['size_kb'] else 999999)
        print(f"\nFastest: {fastest['domain']} at {fastest['time_ms']}ms")
        print(f"Smallest: {smallest['domain']} at {smallest['size_kb']}KB")

if __name__ == "__main__":
    main()