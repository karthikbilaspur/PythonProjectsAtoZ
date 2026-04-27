#!/usr/bin/env python3
"""
Wikipedia Summary v2 - Enhanced
Multi-language, caching, infobox, related links, markdown export
Run: python wiki_summary_v2.py
"""

import requests
import json
import sys
import textwrap
import re
import hashlib
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
from datetime import datetime, timedelta
from urllib.parse import quote

CACHE_DIR = Path.home() / ".wiki_cache"
CACHE_DIR.mkdir(exist_ok=True)
EXPORT_DIR = Path.home() / "wiki_exports"
EXPORT_DIR.mkdir(exist_ok=True)

HEADERS = {
    "User-Agent": "WikiSummaryCLI/2.0 (https://github.com/yourname/wikisummary)"
}

LANGUAGES = {
    "en": "English", "es": "Español", "fr": "Français", "de": "Deutsch",
    "it": "Italiano", "pt": "Português", "ja": "日本語", "zh": "中文",
    "ru": "Русский", "ar": "العربية", "hi": "हिन्दी"
}

CACHE_TTL = timedelta(hours=24)

class WikiAPIError(Exception):
    """Custom exception for API errors"""
    pass

def get_api_url(lang: str = "en") -> str:
    """Build API URL for language"""
    return f"https://{lang}.wikipedia.org/w/api.php"

def cache_key(lang: str, title: str) -> Path:
    """Generate cache file path"""
    h = hashlib.md5(f"{lang}:{title.lower()}".encode()).hexdigest()
    return CACHE_DIR / f"{h}.json"

def load_cache(lang: str, title: str) -> Optional[Dict[str, Any]]:
    """Load from cache if fresh"""
    path = cache_key(lang, title)
    if not path.exists():
        return None
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        cached_time = datetime.fromisoformat(data["_cached_at"])
        if datetime.now() - cached_time > CACHE_TTL:
            return None
        return data["page"]
    except Exception:
        return None

def save_cache(lang: str, title: str, page: Dict[str, Any]) -> None:
    """Save to cache"""
    path = cache_key(lang, title)
    try:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump({"_cached_at": datetime.now().isoformat(), "page": page}, f)
    except IOError:
        pass

def make_request(lang: str, params: Dict[str, str]) -> Dict[str, Any]:
    """Make request to Wikipedia API"""
    params["format"] = "json"
    try:
        resp = requests.get(get_api_url(lang), params=params, headers=HEADERS, timeout=12)
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.HTTPError as e:
        raise WikiAPIError(f"HTTP {resp.status_code}: {e}") from e
    except requests.exceptions.RequestException as e:
        raise WikiAPIError(f"Network error: {e}")
    except ValueError:
        raise WikiAPIError("Invalid JSON from API")

def search_titles(query: str, lang: str = "en", limit: int = 10) -> List[Dict[str, str]]:
    """Search for pages"""
    params = {
        "action": "query",
        "list": "search",
        "srsearch": query,
        "srlimit": limit,
        "srprop": "snippet|titlesnippet"
    }
    data = make_request(lang, params)
    return data.get("query", {}).get("search", [])

def get_page_full(title: str, lang: str = "en") -> Dict[str, Any]:
    """Get extract + infobox + links + categories"""
    # Check cache first
    cached = load_cache(lang, title)
    if cached:
        cached["_from_cache"] = True
        return cached

    params = {
        "action": "query",
        "titles": title,
        "prop": "extracts|info|pageimages|pageprops|categories|links",
        "exintro": 1,
        "explaintext": 1,
        "inprop": "url|displaytitle",
        "piprop": "thumbnail|original",
        "pithumbsize": 400,
        "pllimit": 20, # Related links
        "cllimit": 20, # Categories
        "redirects": 1,
        "plnamespace": 0 # Only main namespace links
    }
    data = make_request(lang, params)
    pages = data.get("query", {}).get("pages", {})
    if not pages:
        raise WikiAPIError(f"No page found for '{title}'")

    page = next(iter(pages.values()))
    if page.get("missing") is not None:
        raise WikiAPIError(f"Page '{title}' does not exist in {LANGUAGES.get(lang, lang)}")

    save_cache(lang, title, page)
    return page

def parse_infobox(title: str, lang: str = "en") -> Dict[str, str]:
    """Try to get infobox data via parse API"""
    params = {
        "action": "parse",
        "page": title,
        "prop": "text",
        "section": 0,
        "redirects": 1
    }
    try:
        data = make_request(lang, params)
        html = data.get("parse", {}).get("text", {}).get("*", "")

        # Extract infobox table rows
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        infobox = soup.find("table", class_="infobox")

        facts = {}
        if infobox:
            for row in infobox.find_all("tr"):
                th = row.find("th")
                td = row.find("td")
                if th and td:
                    key = th.get_text(strip=True).replace("\xa0", " ")
                    val = td.get_text(separator=" ", strip=True).replace("\xa0", " ")
                    # Skip long values
                    if len(key) < 30 and len(val) < 150 and key and val:
                        facts[key] = val
        return facts
    except Exception:
        return {} # Infobox parsing is best-effort

def clean_text(text: str) -> str:
    """Remove citations and normalize whitespace"""
    text = re.sub(r'\[\d+\]', '', text) # [1], [2]
    text = re.sub(r'\[\w+\]', '', text) # [citation needed]
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def is_disambiguation(page: Dict[str, Any]) -> bool:
    """Check if page is disambiguation"""
    props = page.get("pageprops", {})
    if "disambiguation" in props:
        return True
    categories = page.get("categories", [])
    return any("disambiguation" in c.get("title", "").lower() for c in categories)

def display_search_results(results: List[Dict[str, str]]) -> None:
    """Display search results"""
    if not results:
        print("\nNo results found.\n")
        return
    print(f"\nFound {len(results)} results:")
    print("-" * 80)
    for i, item in enumerate(results, 1):
        title = item.get("title", "N/A")
        snippet = re.sub(r'<[^>]+>', '', item.get("snippet", ""))
        snippet = clean_text(snippet)
        print(f"{i:2}. {title}")
        if snippet:
            print(f" {textwrap.fill(snippet, width=76, initial_indent=' ', subsequent_indent=' ')}")
        print()

def display_summary(page: Dict[str, Any], infobox: Dict[str, str], lang: str) -> None:
    """Pretty print page summary with infobox"""
    title = page.get("title", "Unknown")
    displaytitle = page.get("displaytitle", title)
    extract = clean_text(page.get("extract", ""))
    url = page.get("fullurl", "")
    from_cache = page.get("_from_cache", False)

    print("\n" + "=" * 80)
    print(f" {displaytitle} [{LANGUAGES.get(lang, lang)}]")
    if from_cache:
        print(" [cached]")
    print("=" * 80)

    # Infobox facts
    if infobox:
        print("Key Facts:")
        for k, v in list(infobox.items())[:8]: # Limit to 8
            print(f" {k}: {v}")
        print("-" * 80)

    # Summary
    if not extract:
        print("No summary available. This may be a disambiguation page.")
    else:
        # First paragraph only
        first_para = extract.split('\n\n')[0]
        wrapped = textwrap.fill(first_para, width=78)
        print(wrapped)

    print("-" * 80)

    # Links
    links = page.get("links", [])
    if links:
        link_titles = [l["title"] for l in links[:10] if l.get("title")]
        if link_titles:
            print("Related: " + " | ".join(link_titles[:6]))

    # Meta
    print(f"Wikipedia: {url}")
    if page.get("thumbnail", {}).get("source"):
        print(f"Image: {page['thumbnail']['source']}")
    print(f"Page ID: {page.get('pageid')}")
    print("=" * 80 + "\n")

def export_markdown(page: Dict[str, Any], infobox: Dict[str, str], lang: str) -> Path:
    """Export to markdown file"""
    title = page.get("title", "Unknown")
    safe_title = re.sub(r'[^\w\s-]', '', title).strip().replace(' ', '_')
    filename = f"{safe_title}_{lang}_{datetime.now().strftime('%Y%m%d')}.md"
    filepath = EXPORT_DIR / filename

    extract = clean_text(page.get("extract", ""))
    url = page.get("fullurl", "")

    md = [f"# {page.get('displaytitle', title)}\n"]
    md.append(f"*Source: [{LANGUAGES.get(lang, lang)} Wikipedia]({url})*\n")

    if infobox:
        md.append("## Key Facts\n")
        for k, v in infobox.items():
            md.append(f"- **{k}**: {v}")
        md.append("")

    if extract:
        md.append("## Summary\n")
        md.append(extract + "\n")

    links = page.get("links", [])
    if links:
        md.append("## Related Pages\n")
        for l in links[:15]:
            if l.get("title"):
                md.append(f"- {l['title']}")
        md.append("")

    if page.get("thumbnail", {}).get("source"):
        md.append(f"![{title}]({page['thumbnail']['source']})\n")

    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write("\n".join(md))
        print(f"Exported to {filepath}")
        return filepath
    except IOError as e:
        raise WikiAPIError(f"Failed to save markdown: {e}")

def run_cli() -> None:
    """Main CLI"""
    lang = "en"
    last_page = None
    last_infobox = {}
    last_lang = "en"

    print("Wikipedia Summary v2 - Enhanced")
    print("Multi-language, caching, infobox, export")

    while True:
        print(f"\nCurrent language: {LANGUAGES.get(lang, lang)} [{lang}]")
        print("Options:")
        print("1. Look up topic")
        print("2. Search and pick")
        print("3. Random article")
        print("4. Change language")
        print("5. Export last to Markdown")
        print("6. Clear cache")
        print("7. Exit")

        try:
            choice = input("\nSelect [1-7]: ").strip()

            if choice == "7":
                print("Keep learning. Bye!")
                break

            elif choice == "1":
                topic = input("Enter topic: ").strip()
                if not topic:
                    continue
                page = get_page_full(topic, lang)
                if is_disambiguation(page):
                    print("\nThis is a disambiguation page. Use option 2 to search.")
                infobox = parse_infobox(page["title"], lang)
                display_summary(page, infobox, lang)
                last_page, last_infobox, last_lang = page, infobox, lang

            elif choice == "2":
                query = input("Search for: ").strip()
                if not query:
                    continue
                results = search_titles(query, lang, 15)
                display_search_results(results)
                if results:
                    pick = input("Enter number to view, or Enter to skip: ").strip()
                    if pick.isdigit():
                        idx = int(pick) - 1
                        if 0 <= idx < len(results):
                            title = results[idx]["title"]
                            page = get_page_full(title, lang)
                            infobox = parse_infobox(page["title"], lang)
                            display_summary(page, infobox, lang)
                            last_page, last_infobox, last_lang = page, infobox, lang

            elif choice == "3":
                params = {"action": "query", "list": "random", "rnnamespace": 0, "rnlimit": 1}
                data = make_request(lang, params)
                title = data["query"]["random"][0]["title"]
                print(f"\nRandom: {title}")
                page = get_page_full(title, lang)
                infobox = parse_infobox(page["title"], lang)
                display_summary(page, infobox, lang)
                last_page, last_infobox, last_lang = page, infobox, lang

            elif choice == "4":
                print("\nAvailable languages:")
                for code, name in LANGUAGES.items():
                    print(f" {code}: {name}")
                new_lang = input("Enter language code: ").strip().lower()
                if new_lang in LANGUAGES:
                    lang = new_lang
                    print(f"Switched to {LANGUAGES[lang]}")
                else:
                    print("Invalid code.")

            elif choice == "5":
                if not last_page:
                    print("No page to export. Look up something first.")
                    continue
                export_markdown(last_page, last_infobox, last_lang)

            elif choice == "6":
                count = len(list(CACHE_DIR.glob("*.json")))
                for f in CACHE_DIR.glob("*.json"):
                    f.unlink()
                print(f"Cleared {count} cached files.")

            else:
                print("Invalid choice.")

        except WikiAPIError as e:
            print(f"\nError: {e}\n")
        except KeyboardInterrupt:
            print("\n\nExiting!")
            sys.exit(0)
        except Exception as e:
            print(f"\nUnexpected error: {e}\n")

if __name__ == "__main__":
    run_cli()