from typing import Dict, List, Optional
from utils import load_json

class World:
    def __init__(self, data_dir: str = "data"):
        self.rooms: Dict[str, dict] = {r["id"]: r for r in load_json(f"{data_dir}/rooms.json")}
        self.items: Dict[str, dict] = {i["id"]: i for i in load_json(f"{data_dir}/items.json")}
        self.npcs: Dict[str, dict] = {n["id"]: n for n in load_json(f"{data_dir}/npcs.json")}
        self.enemies: Dict[str, dict] = {e["id"]: e for e in load_json(f"{data_dir}/enemies.json")}
        self.recipes: List[dict] = load_json(f"{data_dir}/recipes.json")

    def get_room(self, room_id: str) -> Optional[dict]:
        return self.rooms.get(room_id)

    def get_item(self, item_id: str) -> Optional[dict]:
        return self.items.get(item_id)

    def get_npc(self, npc_id: str) -> Optional[dict]:
        return self.npcs.get(npc_id)

    def get_enemy(self, enemy_id: str) -> Optional[dict]:
        return self.enemies.get(enemy_id)

    def get_npcs_in_room(self, room_id: str, is_night: bool = False) -> List[dict]:
        room = self.get_room(room_id)
        if not room:
            return []
        npcs = []
        for n in room.get("npcs", []):
            npc = self.npcs.get(n)
            if not npc:
                continue
            sched = npc.get("schedule", {})
            loc = sched.get("night" if is_night else "day", room_id)
            if loc == room_id:
                if "requires_flag" in npc:
                    continue # Engine checks this
                npcs.append(npc)
        return npcs

    def get_items_in_room(self, room_id: str) -> List[dict]:
        room = self.get_room(room_id)
        if not room:
            return []
        return [self.items[i] for i in room.get("items", []) if i in self.items]