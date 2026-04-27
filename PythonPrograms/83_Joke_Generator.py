#!/usr/bin/env python3
"""
Random Joke Generator - Uses icanhazdadjoke.com API
No API key needed. Run: python dad_joke_generator.py
"""

import requests
import json
import random
import sys
import textwrap
from typing import Dict, Any, List, Optional
from pathlib import Path
from datetime import datetime

API_URL = "https://icanhazdadjoke.com"
HEADERS = {
    "Accept": "application/json",
    "User-Agent": "DadJokeCLI (https://github.com/yourname/dadjokes)"
}
FAVORITES_FILE = Path.home() / ".dad_jokes_favorites.json"

class JokeAPIError(Exception):
    """Custom exception for API errors"""
    pass

def make_request(url: str, params: Optional[Dict] = None) -> Dict[str, Any]:
    """Make HTTP request to icanhazdadjoke API with error handling"""
    try:
        response = requests.get(url, headers=HEADERS, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as e:
        raise JokeAPIError(f"HTTP Error {response.status_code}: {e}") from e
    except requests.exceptions.ConnectionError:
        raise JokeAPIError("Can't connect to icanhazdadjoke.com. Check your internet.")
    except requests.exceptions.Timeout:
        raise JokeAPIError("Request timed out. The API might be slow.")
    except requests.exceptions.RequestException as e:
        raise JokeAPIError(f"Request failed: {e}")
    except json.JSONDecodeError:
        raise JokeAPIError("Got invalid response from API.")

def get_random_joke() -> Dict[str, str]:
    """Fetch a single random joke"""
    data = make_request(API_URL)
    return {
        "id": data["id"],
        "joke": data["joke"],
        "status": data["status"]
    }

def search_jokes(term: str, limit: int = 30, page: int = 1) -> Dict[str, Any]:
    """Search jokes by keyword. Returns up to 30 per page"""
    params = {
        "term": term,
        "limit": limit,
        "page": page
    }
    url = f"{API_URL}/search"
    return make_request(url, params)

def get_joke_by_id(joke_id: str) -> Dict[str, str]:
    """Fetch specific joke by ID"""
    url = f"{API_URL}/j/{joke_id}"
    data = make_request(url)
    return {
        "id": data["id"],
        "joke": data["joke"],
        "status": data["status"]
    }

def load_favorites() -> List[Dict[str, str]]:
    """Load saved jokes from file"""
    if not FAVORITES_FILE.exists():
        return []
    try:
        with open(FAVORITES_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return []

def save_favorite(joke_data: Dict[str, str]) -> bool:
    """Save a joke to favorites file"""
    favorites = load_favorites()

    # Don't duplicate
    if any(j["id"] == joke_data["id"] for j in favorites):
        return False

    joke_data["saved_at"] = datetime.now().isoformat()
    favorites.append(joke_data)

    try:
        with open(FAVORITES_FILE, 'w', encoding='utf-8') as f:
            json.dump(favorites, f, indent=2, ensure_ascii=False)
        return True
    except IOError:
        return False

def display_joke(joke_data: Dict[str, str], index: Optional[int] = None) -> None:
    """Pretty print a joke with word wrap"""
    prefix = f"[{index}] " if index is not None else ""
    wrapped = textwrap.fill(joke_data["joke"], width=70, initial_indent=prefix,
                           subsequent_indent=" " * len(prefix))
    print("\n" + "=" * 74)
    print(wrapped)
    print(f"ID: {joke_data['id']}")
    print("=" * 74 + "\n")

def display_search_results(results: Dict[str, Any], term: str) -> None:
    """Display paginated search results"""
    total = results["total_jokes"]
    current_page = results["current_page"]
    total_pages = results["total_pages"]
    jokes = results["results"]

    if total == 0:
        print(f"\nNo jokes found for '{term}'. Try another keyword.\n")
        return

    print(f"\nFound {total} jokes for '{term}' - Page {current_page}/{total_pages}")
    for i, joke in enumerate(jokes, 1):
        display_joke(joke, i)

def run_cli() -> None:
    """Main CLI loop"""
    print("Dad Joke Generator - powered by icanhazdadjoke.com")
    print("Press Ctrl+C anytime to exit")

    last_joke = None

    while True:
        print("\nOptions:")
        print("1. Random joke")
        print("2. Search jokes")
        print("3. Get joke by ID")
        print("4. Save last joke to favorites")
        print("5. View favorites")
        print("6. Joke roulette - 5 random jokes")
        print("7. Exit")

        try:
            choice = input("\nSelect [1-7]: ").strip()

            if choice == "7":
                print("Hope you laughed. Bye!")
                break

            elif choice == "1":
                last_joke = get_random_joke()
                display_joke(last_joke)

            elif choice == "2":
                term = input("Search term: ").strip()
                if not term:
                    print("Enter something to search for.")
                    continue
                try:
                    results = search_jokes(term)
                    display_search_results(results, term)

                    # If results exist, let user pick one to save
                    if results["total_jokes"] > 0:
                        pick = input("Enter number to save that joke, or press Enter to skip: ").strip()
                        if pick.isdigit():
                            idx = int(pick) - 1
                            if 0 <= idx < len(results["results"]):
                                last_joke = results["results"][idx]
                                if save_favorite(last_joke):
                                    print("Saved to favorites!")
                                else:
                                    print("Already in favorites.")
                except JokeAPIError as e:
                    print(f"\nError: {e}\n")

            elif choice == "3":
                joke_id = input("Enter joke ID: ").strip()
                if not joke_id:
                    continue
                try:
                    last_joke = get_joke_by_id(joke_id)
                    display_joke(last_joke)
                except JokeAPIError as e:
                    print(f"\nError: {e}\n")

            elif choice == "4":
                if not last_joke:
                    print("No joke to save yet. Get a joke first.")
                    continue
                if save_favorite(last_joke):
                    print("Saved to favorites!")
                else:
                    print("This one's already in your favorites.")

            elif choice == "5":
                favorites = load_favorites()
                if not favorites:
                    print("\nNo favorites saved yet.\n")
                else:
                    print(f"\nYour Favorites ({len(favorites)} total)")
                    for i, joke in enumerate(favorites, 1):
                        saved = datetime.fromisoformat(joke["saved_at"]).strftime("%Y-%m-%d")
                        print(f"\n{i}. Saved {saved}")
                        display_joke(joke)

            elif choice == "6":
                print("\nRoulette mode: 5 random jokes incoming...")
                for i in range(5):
                    try:
                        joke = get_random_joke()
                        display_joke(joke, i + 1)
                        if i < 4:
                            input("Press Enter for next joke...")
                    except JokeAPIError as e:
                        print(f"Error on joke {i+1}: {e}")
                        break

            else:
                print("Invalid choice. Pick 1-7.")

        except JokeAPIError as e:
            print(f"\nError: {e}\n")
        except KeyboardInterrupt:
            print("\n\nExiting. Thanks for the laughs!")
            sys.exit(0)
        except Exception as e:
            print(f"\nUnexpected error: {e}\n")

if __name__ == "__main__":
    run_cli()