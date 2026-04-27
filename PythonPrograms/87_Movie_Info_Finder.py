#!/usr/bin/env python3
"""
Movie Info Finder - OMDB API
Get a free API key at http://www.omdbapi.com/apikey.aspx
Run: python movie_info_finder.py
"""

import requests
import json
import sys
import textwrap
import os
from typing import Dict, Any, List, Optional
from pathlib import Path
from datetime import datetime

API_KEY = os.getenv("OMDB_API_KEY", "YOUR_API_KEY_HERE")
BASE_URL = "http://www.omdbapi.com/"
FAVORITES_FILE = Path.home() / ".movie_favorites.json"
HISTORY_FILE = Path.home() / ".movie_history.json"
MAX_HISTORY = 50

class OMDBAPIError(Exception):
    """Custom exception for API errors"""
    pass

def check_api_key() -> bool:
    """Validate that API key is set"""
    if API_KEY == "YOUR_API_KEY_HERE" or not API_KEY:
        print("Error: OMDB API key not set.")
        print("Set OMDB_API_KEY env variable or edit API_KEY in the script.")
        print("Get a free key at: http://www.omdbapi.com/apikey.aspx")
        return False
    return True

def make_request(params: Dict[str, str]) -> Dict[str, Any]:
    """Make HTTP request to OMDB API"""
    params["apikey"] = API_KEY
    try:
        response = requests.get(BASE_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        if data.get("Response") == "False":
            raise OMDBAPIError(data.get("Error", "Unknown API error"))
        return data

    except requests.exceptions.HTTPError as e:
        raise OMDBAPIError(f"HTTP Error {response.status_code}: {e}") from e
    except requests.exceptions.ConnectionError:
        raise OMDBAPIError("Can't connect to omdbapi.com. Check your internet.")
    except requests.exceptions.Timeout:
        raise OMDBAPIError("Request timed out. OMDB API might be slow.")
    except requests.exceptions.RequestException as e:
        raise OMDBAPIError(f"Request failed: {e}")
    except json.JSONDecodeError:
        raise OMDBAPIError("Got invalid response from OMDB API.")

def search_movies(title: str, year: Optional[str] = None, type_: str = "movie") -> List[Dict[str, Any]]:
    """Search for movies by title. type_: movie, series, episode"""
    params = {"s": title.strip(), "type": type_}
    if year:
        params["y"] = year
    data = make_request(params)
    return data.get("Search", [])

def get_movie_by_title(title: str, year: Optional[str] = None) -> Dict[str, Any]:
    """Get detailed info for exact title match"""
    params = {"t": title.strip(), "plot": "full"}
    if year:
        params["y"] = year
    return make_request(params)

def get_movie_by_id(imdb_id: str) -> Dict[str, Any]:
    """Get detailed info by IMDB ID"""
    params = {"i": imdb_id, "plot": "full"}
    return make_request(params)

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

def add_to_history(movie: Dict[str, Any]) -> None:
    """Add movie to search history"""
    history = load_json_file(HISTORY_FILE)
    imdb_id = movie.get("imdbID")

    # Remove if exists to move to top
    history = [h for h in history if h.get("imdbID")!= imdb_id]

    entry = {
        "imdbID": imdb_id,
        "Title": movie.get("Title"),
        "Year": movie.get("Year"),
        "Type": movie.get("Type"),
        "Poster": movie.get("Poster"),
        "timestamp": datetime.now().isoformat()
    }
    history.insert(0, entry)

    if len(history) > MAX_HISTORY:
        history = history[:MAX_HISTORY]

    save_json_file(HISTORY_FILE, history)

def save_favorite(movie: Dict[str, Any]) -> bool:
    """Save movie to favorites"""
    favorites = load_json_file(FAVORITES_FILE)
    imdb_id = movie.get("imdbID")

    if any(f.get("imdbID") == imdb_id for f in favorites):
        return False

    entry = {
        "imdbID": imdb_id,
        "Title": movie.get("Title"),
        "Year": movie.get("Year"),
        "Type": movie.get("Type"),
        "data": movie,
        "saved_at": datetime.now().isoformat()
    }
    favorites.append(entry)
    return save_json_file(FAVORITES_FILE, favorites)

def format_ratings(ratings: List[Dict[str, str]]) -> str:
    """Format ratings from different sources"""
    if not ratings:
        return "N/A"
    lines = []
    for r in ratings:
        source = r.get("Source", "Unknown")
        value = r.get("Value", "N/A")
        lines.append(f" {source}: {value}")
    return "\n".join(lines)

def display_movie(movie: Dict[str, Any]) -> None:
    """Pretty print full movie details"""
    print("\n" + "=" * 80)
    print(f" {movie.get('Title', 'N/A')} ({movie.get('Year', 'N/A')})")
    print("=" * 80)
    print(f"Rated: {movie.get('Rated', 'N/A')} | Runtime: {movie.get('Runtime', 'N/A')} | "
          f"Genre: {movie.get('Genre', 'N/A')}")
    print(f"Released: {movie.get('Released', 'N/A')} | Type: {movie.get('Type', 'N/A').title()}")
    print("-" * 80)

    # Plot
    plot = movie.get("Plot", "N/A")
    if plot!= "N/A":
        wrapped = textwrap.fill(f"Plot: {plot}", width=78, subsequent_indent=" ")
        print(wrapped)
        print()

    # People
    print(f"Director: {movie.get('Director', 'N/A')}")
    print(f"Writer: {movie.get('Writer', 'N/A')}")
    actors = movie.get("Actors", "N/A")
    wrapped_actors = textwrap.fill(f"Actors: {actors}", width=78, subsequent_indent=" ")
    print(wrapped_actors)
    print()

    # Ratings
    print("Ratings:")
    print(format_ratings(movie.get("Ratings", [])))
    print(f" IMDB Rating: {movie.get('imdbRating', 'N/A')}/10 ({movie.get('imdbVotes', 'N/A')} votes)")
    print(f" Metascore: {movie.get('Metascore', 'N/A')}")
    print()

    # Box office and awards
    if movie.get("BoxOffice") and movie["BoxOffice"]!= "N/A":
        print(f"Box Office: {movie['BoxOffice']}")
    if movie.get("Awards") and movie["Awards"]!= "N/A":
        awards_wrapped = textwrap.fill(f"Awards: {movie['Awards']}", width=78, subsequent_indent=" ")
        print(awards_wrapped)
    print()

    # Production
    print(f"Country: {movie.get('Country', 'N/A')} | Language: {movie.get('Language', 'N/A')}")
    print(f"Production: {movie.get('Production', 'N/A')}")

    # Links
    imdb_id = movie.get("imdbID")
    if imdb_id:
        print(f"IMDB: https://www.imdb.com/title/{imdb_id}/")
    if movie.get("Poster") and movie["Poster"]!= "N/A":
        print(f"Poster: {movie['Poster']}")

    print("=" * 80 + "\n")

def display_search_results(results: List[Dict[str, Any]]) -> None:
    """Display search results list"""
    if not results:
        print("\nNo results found.\n")
        return

    print(f"\nFound {len(results)} results")
    print("-" * 80)
    for i, movie in enumerate(results, 1):
        title = movie.get("Title", "N/A")
        year = movie.get("Year", "N/A")
        type_ = movie.get("Type", "N/A").title()
        imdb_id = movie.get("imdbID", "N/A")
        print(f"{i:2}. {title} ({year}) - {type_} - {imdb_id}")
    print("-" * 80 + "\n")

def display_history() -> None:
    """Show search history"""
    history = load_json_file(HISTORY_FILE)
    if not history:
        print("\nNo search history yet.\n")
        return

    print(f"\nSearch History - Last {len(history)} movies")
    print("-" * 80)
    for i, item in enumerate(history, 1):
        dt = datetime.fromisoformat(item["timestamp"]).strftime("%Y-%m-%d %H:%M")
        print(f"{i:2}. {item['Title']} ({item['Year']}) - {dt}")
    print("-" * 80 + "\n")

def display_favorites() -> None:
    """Show favorite movies"""
    favorites = load_json_file(FAVORITES_FILE)
    if not favorites:
        print("\nNo favorites saved yet.\n")
        return

    print(f"\nFavorite Movies - {len(favorites)} total")
    print("-" * 80)
    for i, item in enumerate(favorites, 1):
        dt = datetime.fromisoformat(item["saved_at"]).strftime("%Y-%m-%d")
        print(f"{i:2}. {item['Title']} ({item['Year']}) - Saved: {dt}")
    print("-" * 80 + "\n")

def run_cli() -> None:
    """Main CLI loop"""
    if not check_api_key():
        sys.exit(1)

    print("Movie Info Finder - OMDB API")
    print("Search movies, TV shows, and episodes")

    last_movie = None

    while True:
        print("\nOptions:")
        print("1. Search by title")
        print("2. Get exact title match")
        print("3. Get by IMDB ID")
        print("4. View search history")
        print("5. View favorites")
        print("6. Save last movie to favorites")
        print("7. Compare two movies")
        print("8. Exit")

        try:
            choice = input("\nSelect [1-8]: ").strip()

            if choice == "8":
                print("That’s all folks. Bye!")
                break

            elif choice == "1":
                title = input("Enter movie/show title: ").strip()
                if not title:
                    print("Title required.")
                    continue
                year = input("Year [optional]: ").strip() or None
                type_ = input("Type [movie/series/episode, default=movie]: ").strip() or "movie"
                if type_ not in ("movie", "series", "episode"):
                    type_ = "movie"

                results = search_movies(title, year, type_)
                display_search_results(results)

                if results:
                    pick = input("Enter number to view details, or Enter to skip: ").strip()
                    if pick.isdigit():
                        idx = int(pick) - 1
                        if 0 <= idx < len(results):
                            imdb_id = results[idx]["imdbID"]
                            movie = get_movie_by_id(imdb_id)
                            display_movie(movie)
                            add_to_history(movie)
                            last_movie = movie

            elif choice == "2":
                title = input("Enter exact title: ").strip()
                if not title:
                    print("Title required.")
                    continue
                year = input("Year [optional]: ").strip() or None
                movie = get_movie_by_title(title, year)
                display_movie(movie)
                add_to_history(movie)
                last_movie = movie

            elif choice == "3":
                imdb_id = input("Enter IMDB ID [e.g. tt0111161]: ").strip()
                if not imdb_id:
                    print("IMDB ID required.")
                    continue
                movie = get_movie_by_id(imdb_id)
                display_movie(movie)
                add_to_history(movie)
                last_movie = movie

            elif choice == "4":
                display_history()
                pick = input("Enter number to view again, or Enter to skip: ").strip()
                if pick.isdigit():
                    history = load_json_file(HISTORY_FILE)
                    idx = int(pick) - 1
                    if 0 <= idx < len(history):
                        imdb_id = history[idx]["imdbID"]
                        movie = get_movie_by_id(imdb_id)
                        display_movie(movie)
                        add_to_history(movie)

            elif choice == "5":
                display_favorites()
                pick = input("Enter number to view, or Enter to skip: ").strip()
                if pick.isdigit():
                    favorites = load_json_file(FAVORITES_FILE)
                    idx = int(pick) - 1
                    if 0 <= idx < len(favorites):
                        display_movie(favorites[idx]["data"])

            elif choice == "6":
                if not last_movie:
                    print("No movie to save. Search for one first.")
                    continue
                if save_favorite(last_movie):
                    print(f"Saved '{last_movie['Title']}' to favorites!")
                else:
                    print(f"'{last_movie['Title']}' is already in favorites.")

            elif choice == "7":
                title1 = input("First movie title: ").strip()
                title2 = input("Second movie title: ").strip()
                if not title1 or not title2:
                    print("Both titles required.")
                    continue
                m1 = get_movie_by_title(title1)
                m2 = get_movie_by_title(title2)

                print("\n" + "=" * 80)
                print(f"COMPARISON: {m1['Title']} vs {m2['Title']}")
                print("=" * 80)
                fields = ["Year", "Rated", "Runtime", "Genre", "Director", "imdbRating",
                          "Metascore", "BoxOffice", "Awards"]
                for f in fields:
                    v1 = m1.get(f, "N/A")
                    v2 = m2.get(f, "N/A")
                    print(f"{f:<12} {v1:<32} | {v2}")
                print("=" * 80 + "\n")

            else:
                print("Invalid choice. Pick 1-8.")

        except OMDBAPIError as e:
            print(f"\nError: {e}\n")
        except KeyboardInterrupt:
            print("\n\nExiting. May the force be with you!")
            sys.exit(0)
        except Exception as e:
            print(f"\nUnexpected error: {e}\n")

if __name__ == "__main__":
    run_cli()