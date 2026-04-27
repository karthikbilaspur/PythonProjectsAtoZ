#!/usr/bin/env python3
"""
NASA APOD Viewer - Astronomy Picture of the Day
Uses api.nasa.gov. Run: python nasa_apod.py
"""

import requests
import json
import sys
import webbrowser
import textwrap
from typing import Dict, Any, Optional
from datetime import datetime, date, timedelta
from pathlib import Path
import os

API_KEY = os.getenv("NASA_API_KEY", "DEMO_KEY") # Replace with your key or use DEMO_KEY
BASE_URL = "https://api.nasa.gov/planetary/apod"
CACHE_DIR = Path.home() / ".nasa_apod_cache"
CACHE_DIR.mkdir(exist_ok=True)

class APODAPIError(Exception):
    """Custom exception for API errors"""
    pass

def make_request(params: Dict[str, str]) -> Dict[str, Any]:
    """Make HTTP request to NASA APOD API"""
    params["api_key"] = API_KEY
    try:
        response = requests.get(BASE_URL, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()

        # API returns error in 200 response sometimes
        if isinstance(data, dict) and data.get("error"):
            raise APODAPIError(f"API Error: {data['error']['message']}")
        return data

    except requests.exceptions.HTTPError as e:
        if response.status_code == 403:
            raise APODAPIError("Invalid API key or rate limit exceeded. DEMO_KEY = 30/hour.") from e
        elif response.status_code == 400:
            raise APODAPIError("Bad request. Check the date format: YYYY-MM-DD") from e
        else:
            raise APODAPIError(f"HTTP Error {response.status_code}: {e}") from e
    except requests.exceptions.ConnectionError:
        raise APODAPIError("Can't connect to api.nasa.gov. Check your internet.")
    except requests.exceptions.Timeout:
        raise APODAPIError("Request timed out. NASA API might be slow.")
    except requests.exceptions.RequestException as e:
        raise APODAPIError(f"Request failed: {e}")
    except json.JSONDecodeError:
        raise APODAPIError("Got invalid response from NASA API.")

def get_apod(date_str: Optional[str] = None) -> Dict[str, Any]:
    """Fetch APOD for specific date or today. date_str format: YYYY-MM-DD"""
    params = {}
    if date_str:
        # Validate date format
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
            params["date"] = date_str
        except ValueError:
            raise APODAPIError("Date must be YYYY-MM-DD format")

    # Check cache first
    cache_file = CACHE_DIR / f"{date_str or 'today'}.json"
    if cache_file.exists():
        # Use cache if today or if cached date matches requested date
        if date_str is None or date_str == date.today().isoformat():
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass

    data = make_request(params)

    # Cache it
    try:
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
    except IOError:
        pass # Caching failed, not critical

    return data

def get_date_range(start_date: str, end_date: str) -> list[Dict[str, Any]]:
    """Fetch APOD for date range. Max 100 days to be nice to the API"""
    try:
        start = datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.strptime(end_date, "%Y-%m-%d")
        if (end - start).days > 100:
            raise APODAPIError("Date range too large. Max 100 days.")
        if start > end:
            raise APODAPIError("Start date must be before end date.")
    except ValueError:
        raise APODAPIError("Dates must be YYYY-MM-DD format")

    params = {"start_date": start_date, "end_date": end_date}
    data = make_request(params)
    return data # Returns list of APOD objects

def download_image(url: str, filename: str) -> Optional[Path]:
    """Download image to cache dir. Returns path if successful"""
    try:
        img_path = CACHE_DIR / filename
        if img_path.exists():
            return img_path

        resp = requests.get(url, timeout=20, stream=True)
        resp.raise_for_status()

        with open(img_path, 'wb') as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)
        return img_path
    except Exception:
        return None

def display_apod(data: Dict[str, Any]) -> None:
    """Pretty print APOD data"""
    date = data["date"]
    title = data["title"]
    explanation = data["explanation"]
    media_type = data["media_type"]
    url = data.get("url", "")
    hdurl = data.get("hdurl", "")
    copyright = data.get("copyright", "Public Domain")

    print("\n" + "=" * 80)
    print(f"NASA Astronomy Picture of the Day")
    print(f"Date: {date}")
    print("=" * 80)
    print(f"Title: {title}")
    print(f"Copyright: {copyright}")
    print(f"Media Type: {media_type}")
    print("-" * 80)

    # Wrap explanation text
    wrapped = textwrap.fill(explanation, width=78)
    print(wrapped)
    print("-" * 80)

    if media_type == "image":
        print(f"Image URL: {url}")
        if hdurl and hdurl!= url:
            print(f"HD Image URL: {hdurl}")

        # Offer to open in browser
        choice = input("\nOpen image in browser? [y/N]: ").strip().lower()
        if choice == 'y':
            webbrowser.open(hdurl or url)

        # Offer to download
        dl = input("Download image? [y/N]: ").strip().lower()
        if dl == 'y':
            ext = url.split('.')[-1].split('?')[0]
            if ext not in ['jpg', 'jpeg', 'png', 'gif']:
                ext = 'jpg'
            filename = f"apod_{date}.{ext}"
            path = download_image(hdurl or url, filename)
            if path:
                print(f"Saved to: {path}")
            else:
                print("Download failed.")

    elif media_type == "video":
        print(f"Video URL: {url}")
        choice = input("\nOpen video in browser? [y/N]: ").strip().lower()
        if choice == 'y':
            webbrowser.open(url)
    else:
        print(f"Media URL: {url}")

    print("=" * 80 + "\n")

def random_date() -> str:
    """Get random date between 1995-06-16 and today"""
    start = datetime(1995, 6, 16) # First APOD
    end = datetime.today()
    delta = end - start
    random_days = random.randint(0, delta.days)
    return (start + timedelta(days=random_days)).strftime("%Y-%m-%d")

def run_cli() -> None:
    """Main CLI loop"""
    print("NASA APOD Viewer")
    print(f"Using API key: {'YOUR KEY' if API_KEY!= 'DEMO_KEY' else 'DEMO_KEY - 30 req/hour limit'}")

    while True:
        print("\nOptions:")
        print("1. Today's APOD")
        print("2. APOD by date")
        print("3. Random APOD")
        print("4. Last 7 days")
        print("5. Date range")
        print("6. Exit")

        try:
            choice = input("\nSelect [1-6]: ").strip()

            if choice == "6":
                print("To infinity and beyond. Bye!")
                break

            elif choice == "1":
                data = get_apod()
                display_apod(data)

            elif choice == "2":
                date_str = input("Enter date YYYY-MM-DD: ").strip()
                if not date_str:
                    print("Date required.")
                    continue
                data = get_apod(date_str)
                display_apod(data)

            elif choice == "3":
                date_str = random_date()
                print(f"Fetching random date: {date_str}")
                data = get_apod(date_str)
                display_apod(data)

            elif choice == "4":
                end = date.today()
                start = end - timedelta(days=6)
                results = get_date_range(start.isoformat(), end.isoformat())
                print(f"\nLast 7 days of APOD - {len(results)} entries")
                for i, item in enumerate(reversed(results), 1):
                    print(f"{i}. {item['date']}: {item['title']}")

                pick = input("\nEnter number to view details, or Enter to skip: ").strip()
                if pick.isdigit():
                    idx = int(pick) - 1
                    if 0 <= idx < len(results):
                        display_apod(results[-(idx+1)])

            elif choice == "5":
                start = input("Start date YYYY-MM-DD: ").strip()
                end = input("End date YYYY-MM-DD: ").strip()
                if not start or not end:
                    print("Both dates required.")
                    continue
                results = get_date_range(start, end)
                print(f"\nFound {len(results)} APODs from {start} to {end}")
                for i, item in enumerate(results, 1):
                    print(f"{i}. {item['date']}: {item['title']}")

            else:
                print("Invalid choice. Pick 1-6.")

        except APODAPIError as e:
            print(f"\nError: {e}\n")
        except KeyboardInterrupt:
            print("\n\nExiting. Keep looking up!")
            sys.exit(0)
        except Exception as e:
            print(f"\nUnexpected error: {e}\n")

if __name__ == "__main__":
    import random
    run_cli()