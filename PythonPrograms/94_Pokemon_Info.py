import requests
import json
from typing import Optional, Dict, List

class PokemonLookup:
    """Fetch Pokemon data from PokeAPI v2."""

    def __init__(self):
        self.base_url = "https://pokeapi.co/api/v2"
        self.session = requests.Session()
        self.type_cache: Dict[str, Dict] = {}

    def _get(self, endpoint: str) -> Optional[Dict]:
        """Generic GET with error handling."""
        try:
            r = self.session.get(f"{self.base_url}/{endpoint}", timeout=10)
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

    def get_pokemon(self, name_or_id: str | int) -> Optional[Dict]:
        """Get core Pokemon data by name or ID."""
        name = str(name_or_id).lower().strip()
        data = self._get(f"pokemon/{name}")
        if not data:
            return None

        # Flatten useful fields
        stats = {s["stat"]["name"]: s["base_stat"] for s in data["stats"]}
        types = [t["type"]["name"] for t in data["types"]]
        abilities = [a["ability"]["name"] for a in data["abilities"]]

        return {
            "id": data["id"],
            "name": data["name"].title(),
            "height_m": data["height"] / 10,
            "weight_kg": data["weight"] / 10,
            "types": types,
            "abilities": abilities,
            "stats": stats,
            "base_exp": data["base_experience"],
            "sprite": data["sprites"]["front_default"],
            "cry": data["cries"]["latest"] if data.get("cries") else None
        }

    def get_species(self, name_or_id: str | int) -> Optional[Dict]:
        """Get species data: flavor text, evolution, catch rate, etc."""
        name = str(name_or_id).lower().strip()
        data = self._get(f"pokemon-species/{name}")
        if not data:
            return None

        # Get English flavor text
        flavor = next((f["flavor_text"].replace("\n", " ").replace("\f", " ")
                      for f in data["flavor_text_entries"]
                      if f["language"]["name"] == "en"), "")

        genus = next((g["genus"] for g in data["genera"]
                     if g["language"]["name"] == "en"), "")

        return {
            "name": data["name"].title(),
            "id": data["id"],
            "genus": genus,
            "flavor_text": flavor,
            "color": data["color"]["name"],
            "habitat": data["habitat"]["name"] if data["habitat"] else "unknown",
            "capture_rate": data["capture_rate"],
            "base_happiness": data["base_happiness"],
            "is_legendary": data["is_legendary"],
            "is_mythical": data["is_mythical"],
            "generation": data["generation"]["name"],
            "evolution_chain_url": data["evolution_chain"]["url"]
        }

    def get_evolution_chain(self, species_data: Dict) -> List[str]:
        """Parse evolution chain from species data."""
        if not species_data or "evolution_chain_url" not in species_data:
            return []

        url = species_data["evolution_chain_url"].replace(self.base_url + "/", "")
        data = self._get(url)
        if not data:
            return []

        chain = []
        def walk(node):
            chain.append(node["species"]["name"].title())
            for evo in node["evolves_to"]:
                walk(evo)

        walk(data["chain"])
        return chain

    def get_type_matchups(self, types: List[str]) -> Dict[str, List[str]]:
        """Calculate weaknesses, resistances, immunities for given types."""
        if not types:
            return {}

        # Load type data and cache it
        all_relations = {"double_damage_from": set(), "half_damage_from": set(),
                        "no_damage_from": set()}

        for t in types:
            if t not in self.type_cache:
                data = self._get(f"type/{t}")
                if data:
                    self.type_cache[t] = data["damage_relations"]
            rel = self.type_cache.get(t, {})
            for key in all_relations:
                all_relations[key].update([x["name"] for x in rel.get(key, [])])

        # Dual-type math: 2x * 2x = 4x, 2x * 0.5x = 1x, any * 0x = 0x
        weak = set()
        resist = set()
        immune = all_relations["no_damage_from"]

        for attack_type in set().union(*all_relations.values()):
            multiplier = 1.0
            for t in types:
                rel = self.type_cache.get(t, {})
                if attack_type in [x["name"] for x in rel.get("double_damage_from", [])]:
                    multiplier *= 2
                elif attack_type in [x["name"] for x in rel.get("half_damage_from", [])]:
                    multiplier *= 0.5
                elif attack_type in [x["name"] for x in rel.get("no_damage_from", [])]:
                    multiplier = 0
                    break
            if multiplier > 1:
                weak.add(f"{attack_type} ({multiplier}x)")
            elif 0 < multiplier < 1:
                resist.add(f"{attack_type} ({multiplier}x)")

        return {
            "weak_to": sorted(weak),
            "resists": sorted(resist),
            "immune_to": sorted(immune)
        }

    def print_card(self, name_or_id: str | int) -> None:
        """Print formatted Pokemon info card."""
        p = self.get_pokemon(name_or_id)
        if not p:
            return

        s = self.get_species(p["id"])
        if not s:
            s = {}

        matchups = self.get_type_matchups(p["types"])
        evo_chain = self.get_evolution_chain(s)

        print("\n" + "=" * 60)
        print(f"#{p['id']:04d} {p['name'].upper():<20} {s.get('genus', '')}")
        print("=" * 60)
        print(f"Type: {', '.join(t.title() for t in p['types'])}")
        print(f"Height: {p['height_m']:.1f} m Weight: {p['weight_kg']:.1f} kg")
        print(f"Abilities: {', '.join(a.replace('-', ' ').title() for a in p['abilities'])}")

        print(f"\nBase Stats:")
        stat_total = sum(p["stats"].values())
        for stat, val in p["stats"].items():
            bar = "█" * (val // 10)
            print(f" {stat.replace('-', ' ').title():<15} {val:>3} {bar}")
        print(f" {'Total':<15} {stat_total:>3}")

        print(f"\nInfo:")
        print(f" {s.get('flavor_text', 'No description available.')}")
        print(f" Habitat: {s.get('habitat', 'unknown').title()}")
        print(f" Legendary: {s.get('is_legendary', False)} "
              f"Mythical: {s.get('is_mythical', False)}")

        if evo_chain and len(evo_chain) > 1:
            print(f" Evolution: {' -> '.join(evo_chain)}")

        if matchups:
            print(f"\nType Matchups:")
            if matchups["weak_to"]:
                print(f" Weak to: {', '.join(matchups['weak_to'])}")
            if matchups["resists"]:
                print(f" Resists: {', '.join(matchups['resists'])}")
            if matchups["immune_to"]:
                print(f" Immune to: {', '.join(matchups['immune_to'])}")

        print(f"\nSprite: {p['sprite']}")
        print("=" * 60)

    def compare(self, name1: str | int, name2: str | int) -> None:
        """Compare base stats of two Pokemon side by side."""
        p1 = self.get_pokemon(name1)
        p2 = self.get_pokemon(name2)
        if not p1 or not p2:
            return

        print(f"\n{p1['name']:^25} vs {p2['name']:^25}")
        print("-" * 55)
        for stat in p1["stats"]:
            v1, v2 = p1["stats"][stat], p2["stats"][stat]
            diff = v1 - v2
            marker = ">" if diff > 0 else "<" if diff < 0 else "="
            print(f"{stat.replace('-', ' ').title():<15} {v1:>3} {marker} {v2:<3} ({diff:+})")
        t1, t2 = sum(p1["stats"].values()), sum(p2["stats"].values())
        print(f"{'Total':<15} {t1:>3} {'>' if t1 > t2 else '<'} {t2:<3} ({t1 - t2:+})")

def main():
    lookup = PokemonLookup()

    # Single lookup
    lookup.print_card("garchomp")
    lookup.print_card(25) # Pikachu

    # Compare
    lookup.compare("charizard", "blastoise")

    # Interactive
    # while True:
    # q = input("\nEnter Pokemon name or ID (q to quit): ").strip()
    # if q.lower() == 'q':
    # break
    # lookup.print_card(q)

if __name__ == "__main__":
    main()