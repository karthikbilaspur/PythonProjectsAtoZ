#!/usr/bin/env python3
"""
Dictionary App - Free Dictionary API
No API key required. Run: python dictionary_app.py
API Docs: https://dictionaryapi.dev/
"""

import requests
import json
import sys
import textwrap
import random
import os
from typing import Dict, Any, List, Optional
from pathlib import Path
from datetime import datetime, date

API_URL = "https://api.dictionaryapi.dev/api/v2/entries/en"
HISTORY_FILE = Path.home() / ".dictionary_history.json"
FAVORITES_FILE = Path.home() / ".dictionary_favorites.json"
MAX_HISTORY = 50

# Word of the day list - curated common words
WOTD_LIST = [
    "serendipity", "ephemeral", "mellifluous", "petrichor", "sonder",
    "quintessential", "ubiquitous", "eloquent", "resilient", "cathartic",
    "surreptitious", "perspicacious", "sagacious", "benevolent", "fastidious",
    "gregarious", "insipid", "juxtapose", "labyrinthine", "nefarious",
    "obfuscate", "paradigm", "quixotic", "recalcitrant", "sycophant"
]

class DictionaryAPIError(Exception):
    """Custom exception for API errors"""
    pass

def make_request(word: str) -> List[Dict[str, Any]]:
    """Make HTTP request to Free Dictionary API"""
    url = f"{API_URL}/{word.lower().strip()}"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response.json()

    except requests.exceptions.HTTPError as e:
        if response.status_code == 404:
            raise DictionaryAPIError(f"No definition found for '{word}'. Check spelling.") from e
        else:
            raise DictionaryAPIError(f"HTTP Error {response.status_code}: {e}") from e
    except requests.exceptions.ConnectionError:
        raise DictionaryAPIError("Can't connect to dictionaryapi.dev. Check your internet.")
    except requests.exceptions.Timeout:
        raise DictionaryAPIError("Request timed out. API might be slow.")
    except requests.exceptions.RequestException as e:
        raise DictionaryAPIError(f"Request failed: {e}")
    except json.JSONDecodeError:
        raise DictionaryAPIError("Got invalid response from API.")

def load_json_file(filepath: Path) -> List[Dict[str, Any]]:
    """Load JSON file safely"""
    if not filepath.exists():
        return []
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return []

def save_json_file(filepath: Path, data: List[Dict[str, Any]]) -> bool:
    """Save data to JSON file"""
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return True
    except IOError:
        return False

def add_to_history(word: str, data: List[Dict[str, Any]]) -> None:
    """Add word lookup to history"""
    history = load_json_file(HISTORY_FILE)

    # Remove if already exists to move to top
    history = [h for h in history if h.get("word", "").lower()!= word.lower()]

    entry = {
        "word": word,
        "timestamp": datetime.now().isoformat(),
        "phonetic": data[0].get("phonetic", ""),
        "first_def": ""
    }

    # Grab first definition for preview
    if data and data[0].get("meanings"):
        meanings = data[0]["meanings"]
        if meanings and meanings[0].get("definitions"):
            entry["first_def"] = meanings[0]["definitions"][0].get("definition", "")[:100]

    history.insert(0, entry)

    # Trim history
    if len(history) > MAX_HISTORY:
        history = history[:MAX_HISTORY]

    save_json_file(HISTORY_FILE, history)

def save_favorite(word: str, data: List[Dict[str, Any]]) -> bool:
    """Save word to favorites"""
    favorites = load_json_file(FAVORITES_FILE)

    # Check if already saved
    if any(f.get("word", "").lower() == word.lower() for f in favorites):
        return False

    entry = {
        "word": word,
        "timestamp": datetime.now().isoformat(),
        "data": data
    }
    favorites.append(entry)
    return save_json_file(FAVORITES_FILE, favorites)

def get_phonetics(entry: Dict[str, Any]) -> List[str]:
    """Extract all phonetic info from entry"""
    phonetics = []

    # Top level phonetic
    if entry.get("phonetic"):
        phonetics.append(entry["phonetic"])

    # Phonetics array with text and audio
    for p in entry.get("phonetics", []):
        if p.get("text"):
            text = p["text"]
            if text not in phonetics:
                phonetics.append(text)
    return phonetics

def get_audio_urls(entry: Dict[str, Any]) -> List[str]:
    """Extract audio URLs from phonetics"""
    urls = []
    for p in entry.get("phonetics", []):
        if p.get("audio"):
            urls.append(p["audio"])
    return urls

def format_definitions(meanings: List[Dict[str, Any]]) -> str:
    """Format all meanings and definitions nicely"""
    output = []
    for i, meaning in enumerate(meanings, 1):
        part_of_speech = meaning.get("partOfSpeech", "unknown")
        output.append(f"\n{i}. {part_of_speech.upper()}")
        output.append("-" * 60)

        definitions = meaning.get("definitions", [])
        for j, defn in enumerate(definitions, 1):
            definition = defn.get("definition", "")
            wrapped = textwrap.fill(definition, width=76, initial_indent=f" {j}. ",
                                   subsequent_indent=" ")
            output.append(wrapped)

            # Example
            if defn.get("example"):
                ex_wrapped = textwrap.fill(f"Example: {defn['example']}", width=76,
                                          initial_indent=" ",
                                          subsequent_indent=" ")
                output.append(ex_wrapped)

            # Synonyms
            if defn.get("synonyms"):
                syns = ", ".join(defn["synonyms"][:8]) # Limit to 8
                syn_wrapped = textwrap.fill(f"Synonyms: {syns}", width=76,
                                           initial_indent=" ",
                                           subsequent_indent=" ")
                output.append(syn_wrapped)

            # Antonyms
            if defn.get("antonyms"):
                ants = ", ".join(defn["antonyms"][:8])
                ant_wrapped = textwrap.fill(f"Antonyms: {ants}", width=76,
                                           initial_indent=" ",
                                           subsequent_indent=" ")
                output.append(ant_wrapped)

            output.append("") # Blank line between defs

        # Meaning-level synonyms/antonyms
        if meaning.get("synonyms"):
            syns = ", ".join(meaning["synonyms"][:10])
            output.append(f" All synonyms: {syns}")
        if meaning.get("antonyms"):
            ants = ", ".join(meaning["antonyms"][:10])
            output.append(f" All antonyms: {ants}")

    return "\n".join(output)

def display_word(data: List[Dict[str, Any]]) -> None:
    """Pretty print full word entry"""
    if not data:
        print("No data to display.")
        return

    entry = data[0] # Use first entry, API can return multiple
    word = entry.get("word", "Unknown")

    print("\n" + "=" * 80)
    print(f" {word.upper()}")
    print("=" * 80)

    # Phonetics
    phonetics = get_phonetics(entry)
    if phonetics:
        print(f"Pronunciation: {' | '.join(phonetics)}")

    # Audio
    audio_urls = get_audio_urls(entry)
    if audio_urls:
        print(f"Audio: {audio_urls[0]}")

    # Origin
    if entry.get("origin"):
        origin_wrapped = textwrap.fill(f"Origin: {entry['origin']}", width=78)
        print(origin_wrapped)

    print("-" * 80)

    # Definitions
    meanings = entry.get("meanings", [])
    if meanings:
        print(format_definitions(meanings))
    else:
        print("No definitions found.")

    # Source URLs
    if entry.get("sourceUrls"):
        print("-" * 80)
        print("Sources:")
        for url in entry["sourceUrls"]:
            print(f" {url}")

    print("=" * 80 + "\n")

def display_history() -> None:
    """Show search history"""
    history = load_json_file(HISTORY_FILE)
    if not history:
        print("\nNo search history yet.\n")
        return

    print(f"\nSearch History - Last {len(history)} words")
    print("-" * 80)
    for i, item in enumerate(history, 1):
        dt = datetime.fromisoformat(item["timestamp"]).strftime("%Y-%m-%d %H:%M")
        word = item["word"]
        phonetic = item.get("phonetic", "")
        preview = item.get("first_def", "")[:50]
        print(f"{i:2}. {word:<20} {phonetic:<15} {dt}")
        if preview:
            print(f" {preview}...")
    print("-" * 80 + "\n")

def display_favorites() -> None:
    """Show favorited words"""
    favorites = load_json_file(FAVORITES_FILE)
    if not favorites:
        print("\nNo favorites saved yet.\n")
        return

    print(f"\nFavorite Words - {len(favorites)} total")
    print("-" * 80)
    for i, item in enumerate(favorites, 1):
        dt = datetime.fromisoformat(item["timestamp"]).strftime("%Y-%m-%d")
        word = item["word"]
        print(f"{i:2}. {word:<25} Saved: {dt}")
    print("-" * 80 + "\n")

def get_word_of_the_day() -> str:
    """Deterministic word of the day based on date"""
    day_of_year = datetime.now().timetuple().tm_yday
    index = day_of_year % len(WOTD_LIST)
    return WOTD_LIST[index]

def export_to_file(word: str, data: List[Dict[str, Any]]) -> bool:
    """Export word definition to text file"""
    filename = f"definition_{word.lower()}_{date.today().isoformat()}.txt"
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            entry = data[0]
            f.write(f"{word.upper()}\n")
            f.write("=" * 80 + "\n\n")

            phonetics = get_phonetics(entry)
            if phonetics:
                f.write(f"Pronunciation: {' | '.join(phonetics)}\n\n")

            if entry.get("origin"):
                f.write(f"Origin: {entry['origin']}\n\n")

            meanings = entry.get("meanings", [])
            for i, meaning in enumerate(meanings, 1):
                f.write(f"\n{i}. {meaning.get('partOfSpeech', 'unknown').upper()}\n")
                f.write("-" * 60 + "\n")
                for j, defn in enumerate(meaning.get("definitions", []), 1):
                    f.write(f" {j}. {defn.get('definition', '')}\n")
                    if defn.get("example"):
                        f.write(f" Example: {defn['example']}\n")
                    if defn.get("synonyms"):
                        f.write(f" Synonyms: {', '.join(defn['synonyms'])}\n")
                    if defn.get("antonyms"):
                        f.write(f" Antonyms: {', '.join(defn['antonyms'])}\n")
                    f.write("\n")

        print(f"Exported to {filename}")
        return True
    except IOError:
        print("Failed to export file.")
        return False

def run_cli() -> None:
    """Main CLI loop"""
    print("Dictionary App - Free Dictionary API")
    print("No API key needed. Unlimited lookups.")

    # Show word of the day
    wotd = get_word_of_the_day()
    print(f"\nWord of the Day: {wotd}")
    try:
        wotd_data = make_request(wotd)
        print(f"Pronunciation: {get_phonetics(wotd_data[0])[0] if get_phonetics(wotd_data[0]) else 'N/A'}")
        if wotd_data[0].get("meanings"):
            first_def = wotd_data[0]["meanings"][0]["definitions"][0]["definition"]
            print(f"Definition: {textwrap.fill(first_def, width=70)}")
    except DictionaryAPIError:
        print("Could not fetch word of the day.")

    while True:
        print("\nOptions:")
        print("1. Look up word")
        print("2. Random word")
        print("3. Word of the day")
        print("4. Search history")
        print("5. View favorites")
        print("6. Save last word to favorites")
        print("7. Export last word to file")
        print("8. Clear history")
        print("9. Exit")

        last_word = None
        last_data = None

        try:
            choice = input("\nSelect [1-9]: ").strip()

            if choice == "9":
                print("Goodbye! Keep learning new words.")
                break

            elif choice == "1":
                word = input("Enter word: ").strip()
                if not word:
                    print("Word required.")
                    continue
                data = make_request(word)
                display_word(data)
                add_to_history(word, data)
                last_word = word
                last_data = data

            elif choice == "2":
                word = random.choice(WOTD_LIST)
                print(f"Random word: {word}")
                data = make_request(word)
                display_word(data)
                add_to_history(word, data)
                last_word = word
                last_data = data

            elif choice == "3":
                word = get_word_of_the_day()
                data = make_request(word)
                display_word(data)
                add_to_history(word, data)
                last_word = word
                last_data = data

            elif choice == "4":
                display_history()
                pick = input("Enter number to look up again, or Enter to skip: ").strip()
                if pick.isdigit():
                    history = load_json_file(HISTORY_FILE)
                    idx = int(pick) - 1
                    if 0 <= idx < len(history):
                        word = history[idx]["word"]
                        data = make_request(word)
                        display_word(data)
                        add_to_history(word, data)

            elif choice == "5":
                display_favorites()
                pick = input("Enter number to view, or Enter to skip: ").strip()
                if pick.isdigit():
                    favorites = load_json_file(FAVORITES_FILE)
                    idx = int(pick) - 1
                    if 0 <= idx < len(favorites):
                        display_word(favorites[idx]["data"])

            elif choice == "6":
                if not last_word or not last_data:
                    print("No word to save. Look up a word first.")
                    continue
                if save_favorite(last_word, last_data):
                    print(f"Saved '{last_word}' to favorites!")
                else:
                    print(f"'{last_word}' is already in favorites.")

            elif choice == "7":
                if not last_word or not last_data:
                    print("No word to export. Look up a word first.")
                    continue
                export_to_file(last_word, last_data)

            elif choice == "8":
                confirm = input("Clear all search history? [y/N]: ").strip().lower()
                if confirm == 'y':
                    save_json_file(HISTORY_FILE, [])
                    print("History cleared.")

            else:
                print("Invalid choice. Pick 1-9.")

        except DictionaryAPIError as e:
            print(f"\nError: {e}\n")
        except KeyboardInterrupt:
            print("\n\nExiting. Expand your vocabulary!")
            sys.exit(0)
        except Exception as e:
            print(f"\nUnexpected error: {e}\n")

if __name__ == "__main__":
    run_cli()