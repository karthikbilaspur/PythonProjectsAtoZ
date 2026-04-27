import requests
import json
from typing import Optional, Dict, List
from datetime import datetime

class AnimeLookup:
    """Fetch anime data from Jikan API v4 (MyAnimeList)."""

    def __init__(self):
        self.base_url = "https://api.jikan.moe/v4"
        self.session = requests.Session()

    def _get(self, endpoint: str) -> Optional[Dict]:
        """Generic GET with rate limit handling."""
        try:
            r = self.session.get(f"{self.base_url}/{endpoint}", timeout=15)
            if r.status_code == 429:
                print("Rate limited. Waiting 1s...")
                time.sleep(1)
                r = self.session.get(f"{self.base_url}/{endpoint}", timeout=15)
            r.raise_for_status()
            return r.json()
        except requests.HTTPError as e:
            if e.response.status_code == 404:
                print(f"Not found: {endpoint}")
            else:
                print(f"API error: {e}")
            return None
        except requests.RequestException as e:
            print(f"Request failed: {e}")
            return None

    def search_anime(self, query: str, limit: int = 5) -> List[Dict]:
        """Search anime by title. Returns list of basic info."""
        data = self._get(f"anime?q={query}&limit={limit}&sfw")
        if not data or "data" not in data:
            return []

        results = []
        for a in data["data"]:
            results.append({
                "mal_id": a["mal_id"],
                "title": a["title"],
                "title_english": a["title_english"],
                "year": a["year"],
                "type": a["type"],
                "episodes": a["episodes"],
                "score": a["score"],
                "status": a["status"]
            })
        return results

    def get_anime(self, mal_id: int) -> Optional[Dict]:
        """Get full anime data by MyAnimeList ID."""
        data = self._get(f"anime/{mal_id}/full")
        if not data or "data" not in data:
            return None

        a = data["data"]
        genres = [g["name"] for g in a["genres"]]
        themes = [t["name"] for t in a["themes"]]
        studios = [s["name"] for s in a["studios"]]
        producers = [p["name"] for p in a["producers"]][:3] # limit to 3

        aired_from = a["aired"].get("from")
        aired_to = a["aired"].get("to")
        if aired_from:
            aired_from = aired_from[:10]
        if aired_to:
            aired_to = aired_to[:10]

        return {
            "mal_id": a["mal_id"],
            "url": a["url"],
            "title": a["title"],
            "title_english": a["title_english"],
            "title_japanese": a["title_japanese"],
            "type": a["type"],
            "source": a["source"],
            "episodes": a["episodes"],
            "status": a["status"],
            "airing": a["airing"],
            "aired_string": a["aired"]["string"],
            "aired_from": aired_from,
            "aired_to": aired_to,
            "duration": a["duration"],
            "rating": a["rating"],
            "score": a["score"],
            "scored_by": a["scored_by"],
            "rank": a["rank"],
            "popularity": a["popularity"],
            "members": a["members"],
            "favorites": a["favorites"],
            "synopsis": a["synopsis"],
            "background": a["background"],
            "season": a["season"],
            "year": a["year"],
            "genres": genres,
            "themes": themes,
            "studios": studios,
            "producers": producers,
            "image": a["images"]["jpg"]["large_image_url"],
            "trailer": a["trailer"]["url"] if a["trailer"] else None
        }

    def get_characters(self, mal_id: int, limit: int = 5) -> List[Dict]:
        """Get main characters and voice actors."""
        data = self._get(f"anime/{mal_id}/characters")
        if not data or "data" not in data:
            return []

        chars = []
        for c in data["data"][:limit]:
            va = next((v["person"]["name"] for v in c["voice_actors"]
                      if v["language"] == "Japanese"), "N/A")
            chars.append({
                "name": c["character"]["name"],
                "role": c["role"],
                "va_japanese": va,
                "image": c["character"]["images"]["jpg"]["image_url"]
            })
        return chars

    def get_relations(self, mal_id: int) -> Dict[str, List[str]]:
        """Get related anime: sequel, prequel, side story, etc."""
        data = self._get(f"anime/{mal_id}/relations")
        if not data or "data" not in data:
            return {}

        relations = {}
        for r in data["data"]:
            rel_type = r["relation"]
            titles = [e["name"] for e in r["entry"] if e["type"] == "anime"]
            if titles:
                relations[rel_type] = titles
        return relations

    def get_recommendations(self, mal_id: int, limit: int = 5) -> List[Dict]:
        """Get MAL user recommendations for this anime."""
        data = self._get(f"anime/{mal_id}/recommendations")
        if not data or "data" not in data:
            return []

        recs = []
        for r in data["data"][:limit]:
            recs.append({
                "title": r["entry"]["title"],
                "mal_id": r["entry"]["mal_id"],
                "votes": r["votes"]
            })
        return recs

    def print_card(self, name_or_id: str | int) -> None:
        """Print formatted anime info card."""
        # If string, search first
        if isinstance(name_or_id, str) and not name_or_id.isdigit():
            results = self.search_anime(name_or_id, limit=1)
            if not results:
                print(f"No results for '{name_or_id}'")
                return
            mal_id = results[0]["mal_id"]
            print(f"Found: {results[0]['title']} ({results[0]['year']})")
        else:
            mal_id = int(name_or_id)

        a = self.get_anime(mal_id)
        if not a:
            return

        chars = self.get_characters(mal_id, limit=5)
        relations = self.get_relations(mal_id)
        recs = self.get_recommendations(mal_id, limit=3)

        print("\n" + "=" * 70)
        title_line = f"{a['title']}"
        if a['title_english'] and a['title_english']!= a['title']:
            title_line += f" / {a['title_english']}"
        print(f"#{a['mal_id']} {title_line}")
        print("=" * 70)

        print(f"Type: {a['type']} Episodes: {a['episodes']} Status: {a['status']}")
        print(f"Aired: {a['aired_string']} Duration: {a['duration']}")
        print(f"Studios: {', '.join(a['studios']) if a['studios'] else 'N/A'}")
        print(f"Source: {a['source']} Rating: {a['rating']}")

        print(f"\nScore: {a['score']} / 10 ({a['scored_by']:,} users)")
        print(f"Rank: #{a['rank']} Popularity: #{a['popularity']} Members: {a['members']:,}")

        print(f"\nGenres: {', '.join(a['genres'])}")
        if a['themes']:
            print(f"Themes: {', '.join(a['themes'])}")

        if a['synopsis']:
            syn = a['synopsis'][:400] + "..." if len(a['synopsis']) > 400 else a['synopsis']
            print(f"\nSynopsis:\n {syn}")

        if chars:
            print(f"\nMain Characters:")
            for c in chars:
                print(f" - {c['name']} ({c['role']}) VA: {c['va_japanese']}")

        if relations:
            print(f"\nRelated Anime:")
            for rel, titles in relations.items():
                print(f" {rel}: {', '.join(titles[:2])}")

        if recs:
            print(f"\nRecommendations:")
            for r in recs:
                print(f" - {r['title']} ({r['votes']} votes)")

        print(f"\nMAL: {a['url']}")
        if a['trailer']:
            print(f"Trailer: {a['trailer']}")
        print("=" * 70)

    def compare(self, id1: int, id2: int) -> None:
        """Compare two anime side by side."""
        a1 = self.get_anime(id1)
        a2 = self.get_anime(id2)
        if not a1 or not a2:
            return

        print(f"\n{a1['title'][:30]:^33} vs {a2['title'][:30]:^33}")
        print("-" * 70)
        fields = [
            ("Score", a1['score'], a2['score']),
            ("Rank", a1['rank'], a2['rank']),
            ("Popularity", a1['popularity'], a2['popularity']),
            ("Members", a1['members'], a2['members']),
            ("Episodes", a1['episodes'], a2['episodes']),
            ("Year", a1['year'], a2['year'])
        ]
        for name, v1, v2 in fields:
            v1_str = f"{v1:,}" if isinstance(v1, int) and v1 else str(v1)
            v2_str = f"{v2:,}" if isinstance(v2, int) and v2 else str(v2)
            print(f"{name:<12} {v1_str:>15} | {v2_str:<15}")

def main():
    lookup = AnimeLookup()

    # Search and print
    lookup.print_card("Attack on Titan")
    lookup.print_card(16498) # Shingeki no Kyojin MAL ID

    # Compare
    # lookup.compare(16498, 5114) # AoT vs FMA Brotherhood

    # Interactive mode
    # while True:
    # q = input("\nEnter anime name or MAL ID (q to quit): ").strip()
    # if q.lower() == 'q':
    # break
    # lookup.print_card(q)

if __name__ == "__main__":
    import time
    main()