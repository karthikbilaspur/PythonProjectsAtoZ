#!/usr/bin/env python3
"""
Image Downloader
Downloads all images from a webpage to a folder.
Usage: python image_downloader.py <url>
"""

import os
import sys
import argparse
import requests
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import hashlib
import base64
import mimetypes

# === CONFIG ===
SAVE_FOLDER = "downloaded_images"
TIMEOUT = 15
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}
MIN_SIZE_BYTES = 1024 # Skip tiny tracking pixels < 1KB
# === END CONFIG ===

def setup_folder(folder):
    if not os.path.exists(folder):
        os.makedirs(folder)
        print(f"Created folder: {folder}")

def get_filename_from_url(url, content_type=None):
    """Extract filename from URL or generate from hash"""
    parsed = urlparse(url)
    name = os.path.basename(parsed.path)

    # If no filename or extension, make one
    if not name or "." not in name:
        ext = ".jpg" # default
        if content_type:
            ext = mimetypes.guess_extension(content_type) or ".jpg"
        name = hashlib.md5(url.encode()).hexdigest()[:12] + ext

    # Sanitize
    invalid = '<>:"/\\|?*'
    for char in invalid:
        name = name.replace(char, "_")
    return name[:200] # Avoid too-long names

def download_image(img_url, folder, seen_urls):
    """Download single image, skip if already seen"""
    if img_url in seen_urls:
        return None

    # Handle data URLs: data:image/png;base64,iVBOR...
    if img_url.startswith("data:image"):
        try:
            header, encoded = img_url.split(",", 1)
            ext = header.split("/")[1].split(";")[0]
            data = base64.b64decode(encoded)
            if len(data) < MIN_SIZE_BYTES:
                return None
            filename = hashlib.md5(img_url[:100].encode()).hexdigest()[:12] + f".{ext}"
            filepath = os.path.join(folder, filename)
            with open(filepath, "wb") as f:
                f.write(data)
            seen_urls.add(img_url)
            return filename, len(data)
        except Exception as e:
            print(f"Failed data URL: {e}")
            return None

    try:
        r = requests.get(img_url, headers=HEADERS, timeout=TIMEOUT, stream=True)
        r.raise_for_status()

        content_type = r.headers.get("content-type", "")
        if not content_type.startswith("image"):
            return None

        # Check size
        content_len = r.headers.get("content-length")
        if content_len and int(content_len) < MIN_SIZE_BYTES:
            return None

        filename = get_filename_from_url(img_url, content_type)
        filepath = os.path.join(folder, filename)

        # Handle duplicate filenames
        base, ext = os.path.splitext(filename)
        counter = 1
        while os.path.exists(filepath):
            filename = f"{base}_{counter}{ext}"
            filepath = os.path.join(folder, filename)
            counter += 1

        total = 0
        with open(filepath, "wb") as f:
            for chunk in r.iter_content(8192):
                f.write(chunk)
                total += len(chunk)

        if total < MIN_SIZE_BYTES:
            os.remove(filepath)
            return None

        seen_urls.add(img_url)
        return filename, total

    except Exception as e:
        print(f"Failed {img_url[:80]}... | {type(e).__name__}")
        return None

def scrape_images(page_url, folder):
    """Find all img tags + CSS background images and download"""
    print(f"Scraping: {page_url}")
    try:
        r = requests.get(page_url, headers=HEADERS, timeout=TIMEOUT)
        r.raise_for_status()
    except Exception as e:
        print(f"ERROR fetching page: {e}")
        return

    soup = BeautifulSoup(r.text, "html.parser")
    base_url = r.url # After redirects

    img_urls = set()
    seen_urls = set()

    # 1. Standard <img src="">
    for img in soup.find_all("img"):
        src = img.get("src") or img.get("data-src") or img.get("data-lazy-src")
        if src:
            img_urls.add(urljoin(base_url, src))

    # 2. <source srcset=""> in <picture>
    for source in soup.find_all("source"):
        srcset = source.get("srcset")
        if srcset:
            # srcset can be "img1.jpg 1x, img2.jpg 2x"
            for part in srcset.split(","):
                url = part.strip().split(" ")[0]
                if url:
                    img_urls.add(urljoin(base_url, url))

    # 3. Inline CSS background-image: url(...)
    import re
    for tag in soup.find_all(style=True):
        matches = re.findall(r'url\(["\']?(.*?)["\']?\)', tag["style"])
        for url in matches:
            if url and not url.startswith("data:"):
                img_urls.add(urljoin(base_url, url))

    # 4. <link rel="icon"> favicons
    for link in soup.find_all("link", rel=lambda x: x and "icon" in x):
        href = link.get("href")
        if href:
            img_urls.add(urljoin(base_url, href))

    if not img_urls:
        print("No image URLs found")
        return

    print(f"Found {len(img_urls)} potential images. Downloading...")
    setup_folder(folder)

    downloaded = 0
    total_bytes = 0
    for i, img_url in enumerate(img_urls, 1):
        result = download_image(img_url, folder, seen_urls)
        if result:
            filename, size = result
            downloaded += 1
            total_bytes += size
            print(f"[{i}/{len(img_urls)}] Saved {filename} ({size/1024:.1f} KB)")

    print(f"\nDone. Downloaded {downloaded}/{len(img_urls)} images")
    print(f"Total: {total_bytes/1024/1024:.2f} MB saved to {os.path.abspath(folder)}")

def main():
    parser = argparse.ArgumentParser(description="Download all images from a webpage")
    parser.add_argument("url", nargs="?", help="Webpage URL")
    parser.add_argument("-o", "--output", default=SAVE_FOLDER, help="Output folder")
    parser.add_argument("--min-size", type=int, default=MIN_SIZE_BYTES, help="Min image size in bytes")
    args = parser.parse_args()

    global MIN_SIZE_BYTES
    MIN_SIZE_BYTES = args.min_size

    url = args.url or input("Enter webpage URL: ").strip()
    if not url:
        print("No URL provided")
        return

    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    scrape_images(url, args.output)

if __name__ == "__main__":
    main()