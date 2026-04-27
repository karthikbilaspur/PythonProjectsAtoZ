#!/usr/bin/env python3
"""
News Headline Scraper - requests + BeautifulSoup
Scrapes headlines from multiple news sites. No API keys needed.
Run: python news_scraper.py
"""

import requests
from bs4 import BeautifulSoup
import json
import csv
import sys
import time
import random
from typing import Dict, List, Any, Optional
from pathlib import Path
from datetime import datetime
from urllib.parse import urljoin, urlparse

# Config
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "DNT": "1",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1"
}

TIMEOUT = 15
SAVE_DIR = Path.home() / "news_scrapes"
SAVE_DIR.mkdir(exist_ok=True)

# Site configs: url, parser, headline selectors, link extraction
SITES = {
    "bbc": {
        "name": "BBC News",
        "url": "https://www.bbc.com/news",
        "selectors": [
            'h2[data-testid="card-headline"]',
            'a[data-testid="internal-link"] h2',
            'h3.gs-c-promo-heading__title'
        ],
        "base_url": "https://www.bbc.com"
    },
    "reuters": {
        "name": "Reuters",
        "url": "https://www.reuters.com",
        "selectors": [
            'a[data-testid="Heading"]',
            'h3[data-testid="Heading"]',
            'a.text__text__1FZLe'
        ],
        "base_url": "https://www.reuters.com"
    },
    "ap": {
        "name": "Associated Press",
        "url": "https://apnews.com",
        "selectors": [
            'h2.PagePromo-title',
            'h3.PagePromo-title',
            'div.PagePromoContent h2',
            'a[data-key="card-headline"]'
        ],
        "base_url": "https://apnews.com"
    },
    "npr": {
        "name": "NPR",
        "url": "https://www.npr.org/sections/news/",
        "selectors": [
            'h2.title',
            'h3.title',
            'a > h3',
            'div.item-info h2'
        ],
        "base_url": "https://www.npr.org"
    },
    "theguardian": {
        "name": "The Guardian",
        "url": "https://www.theguardian.com/us",
        "selectors": [
            'a[data-link-name="article"] h3',
            'h3.fc-item__title',
            'a.js-headline-text'
        ],
        "base_url": "https://www.theguardian.com"
    }
}

class ScraperError(Exception):
    """Custom exception for scraper errors"""
    pass

def get_parser() -> str:
    """Choose best available parser"""
    try:
        import lxml
        return "lxml"
    except ImportError:
        return "html.parser"

def fetch_page(url: str) -> Optional[BeautifulSoup]:
    """Fetch and parse a page"""
    try:
        # Random delay to be polite
        time.sleep(random.uniform(0.5, 1.5))
        response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        response.raise_for_status()

        parser = get_parser()
        soup = BeautifulSoup(response.text, parser)
        return soup

    except requests.exceptions.HTTPError as e:
        raise ScraperError(f"HTTP Error {response.status_code} for {url}: {e}") from e
    except requests.exceptions.ConnectionError:
        raise ScraperError(f"Connection error. Can't reach {url}")
    except requests.exceptions.Timeout:
        raise ScraperError(f"Request timed out for {url}")
    except requests.exceptions.RequestException as e:
        raise ScraperError(f"Request failed for {url}: {e}")

def extract_headlines(soup: BeautifulSoup, site_config: Dict[str, Any]) -> List[Dict[str, str]]:
    """Extract headlines using site-specific selectors"""
    headlines = []
    seen_texts = set()

    for selector in site_config["selectors"]:
        elements = soup.select(selector)
        for elem in elements:
            # Get text
            text = elem.get_text(strip=True)
            if not text or len(text) < 15: # Skip short fragments
                continue
            if text in seen_texts: # Dedupe
                continue

            # Get link
            link = None
            # If element is a link
            if elem.name == "a" and elem.get("href"):
                link = elem["href"]
            # If parent is a link
            elif elem.parent and elem.parent.name == "a" and elem.parent.get("href"):
                link = elem.parent["href"]
            # If child is a link
            else:
                link_tag = elem.find("a")
                if link_tag and link_tag.get("href"):
                    link = link_tag["href"]

            # Make absolute URL
            if link:
                link = urljoin(site_config["base_url"], link)

            headlines.append({
                "headline": text,
                "url": link or "",
                "source": site_config["name"],
                "scraped_at": datetime.now().isoformat()
            })
            seen_texts.add(text)

    return headlines

def scrape_site(site_key: str) -> List[Dict[str, str]]:
    """Scrape a single site"""
    if site_key not in SITES:
        raise ScraperError(f"Unknown site: {site_key}")

    site_config = SITES[site_key]
    print(f"Scraping {site_config['name']}...")

    soup = fetch_page(site_config["url"])
    if not soup:
        return []

    headlines = extract_headlines(soup, site_config)
    print(f"Found {len(headlines)} headlines from {site_config['name']}")
    return headlines

def scrape_all() -> List[Dict[str, str]]:
    """Scrape all configured sites"""
    all_headlines = []
    errors = []

    for site_key in SITES:
        try:
            headlines = scrape_site(site_key)
            all_headlines.extend(headlines)
        except ScraperError as e:
            errors.append(f"{SITES[site_key]['name']}: {e}")
            print(f"Error: {e}")

    if errors:
        print(f"\nCompleted with {len(errors)} errors:")
        for err in errors:
            print(f" {err}")

    return all_headlines

def display_headlines(headlines: List[Dict[str, str]], limit: int = 30) -> None:
    """Print headlines to console"""
    if not headlines:
        print("\nNo headlines found.\n")
        return

    print(f"\n{'=' * 100}")
    print(f"Headlines - Showing {min(len(headlines), limit)} of {len(headlines)}")
    print(f"{'=' * 100}")

    for i, item in enumerate(headlines[:limit], 1):
        headline = item["headline"]
        source = item["source"]
        url = item["url"]

        print(f"\n{i:2}. {headline}")
        print(f" Source: {source}")
        if url:
            print(f" URL: {url}")

    print(f"\n{'=' * 100}\n")

def save_to_json(headlines: List[Dict[str, str]], filename: Optional[str] = None) -> Path:
    """Save headlines to JSON"""
    if not filename:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"headlines_{timestamp}.json"

    filepath = SAVE_DIR / filename
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(headlines, f, indent=2, ensure_ascii=False)
        print(f"Saved {len(headlines)} headlines to {filepath}")
        return filepath
    except IOError as e:
        raise ScraperError(f"Failed to save JSON: {e}")

def save_to_csv(headlines: List[Dict[str, str]], filename: Optional[str] = None) -> Path:
    """Save headlines to CSV"""
    if not filename:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"headlines_{timestamp}.csv"

    filepath = SAVE_DIR / filename
    try:
        with open(filepath, 'w', encoding='utf-8', newline='') as f:
            if not headlines:
                return filepath

            fieldnames = ["headline", "source", "url", "scraped_at"]
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(headlines)

        print(f"Saved {len(headlines)} headlines to {filepath}")
        return filepath
    except IOError as e:
        raise ScraperError(f"Failed to save CSV: {e}")

def search_headlines(headlines: List[Dict[str, str]], keyword: str) -> List[Dict[str, str]]:
    """Filter headlines by keyword"""
    keyword_lower = keyword.lower()
    return [h for h in headlines if keyword_lower in h["headline"].lower()]

def run_cli() -> None:
    """Main CLI loop"""
    print("News Headline Scraper")
    print("Scrapes BBC, Reuters, AP, NPR, The Guardian")
    print(f"Saves to: {SAVE_DIR}")

    last_headlines = []

    while True:
        print("\nOptions:")
        print("1. Scrape all sites")
        print("2. Scrape single site")
        print("3. Search last scrape")
        print("4. Save last scrape to JSON")
        print("5. Save last scrape to CSV")
        print("6. View last scrape")
        print("7. Exit")

        try:
            choice = input("\nSelect [1-7]: ").strip()

            if choice == "7":
                print("Stay informed. Bye!")
                break

            elif choice == "1":
                last_headlines = scrape_all()
                display_headlines(last_headlines, limit=25)

            elif choice == "2":
                print("\nAvailable sites:")
                for i, (key, val) in enumerate(SITES.items(), 1):
                    print(f" {i}. {val['name']} ({key})")
                site_pick = input("Enter site key: ").strip().lower()
                if site_pick not in SITES:
                    print("Invalid site key.")
                    continue
                last_headlines = scrape_site(site_pick)
                display_headlines(last_headlines, limit=30)

            elif choice == "3":
                if not last_headlines:
                    print("No headlines to search. Scrape something first.")
                    continue
                keyword = input("Enter keyword: ").strip()
                if not keyword:
                    continue
                results = search_headlines(last_headlines, keyword)
                print(f"\nFound {len(results)} matches for '{keyword}'")
                display_headlines(results, limit=50)

            elif choice == "4":
                if not last_headlines:
                    print("No headlines to save. Scrape something first.")
                    continue
                filename = input("Filename [press Enter for auto]: ").strip() or None
                save_to_json(last_headlines, filename)

            elif choice == "5":
                if not last_headlines:
                    print("No headlines to save. Scrape something first.")
                    continue
                filename = input("Filename [press Enter for auto]: ").strip() or None
                save_to_csv(last_headlines, filename)

            elif choice == "6":
                if not last_headlines:
                    print("No headlines cached. Scrape something first.")
                    continue
                display_headlines(last_headlines, limit=50)

            else:
                print("Invalid choice. Pick 1-7.")

        except ScraperError as e:
            print(f"\nError: {e}\n")
        except KeyboardInterrupt:
            print("\n\nExiting. Read responsibly!")
            sys.exit(0)
        except Exception as e:
            print(f"\nUnexpected error: {e}\n")

if __name__ == "__main__":
    run_cli()