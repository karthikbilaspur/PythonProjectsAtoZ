from typing import Dict, List, Set

class Player:
    def __init__(self):
        self.location: str = "forest_entrance"
        self.inventory: List[str] = []
        self.flags: Dict[str, bool] = {"is_night": False}
        self.visited: Set[str] = set()
        self.stats: Dict[str, int] = {"hp": 100, "max_hp": 100, "strength": 3}
        self.max_weight: int = 15
        self.turn: int = 0

    def has_item(self, item_id: str) -> bool:
        return item_id in self.inventory

    def has_any(self, item_ids: List[str]) -> bool:
        return any(i in self.inventory for i in item_ids)

    def get_weight(self, world) -> int:
        total = 0
        for iid in self.inventory:
            item = world.get_item(iid)
            if item:
                total += item.get("weight", 0)
        return total

    def can_carry(self, item_id: str, world) -> bool:
        item = world.get_item(item_id)
        if not item:
            return False
        return self.get_weight(world) + item.get("weight", 0) <= self.max_weight

    def add_item(self, item_id: str):
        if item_id not in self.inventory:
            self.inventory.append(item_id)

    def remove_item(self, item_id: str):
        if item_id in self.inventory:
            self.inventory.remove(item_id)

    def set_flag(self, flag: str, value: bool = True):
        self.flags[flag] = value

    def check_flag(self, flag: str) -> bool:
        return self.flags.get(flag, False)

    def take_damage(self, amt: int):
        self.stats["hp"] = max(0, self.stats["hp"] - amt)

    def is_alive(self) -> bool:
        return self.stats["hp"] > 0

    def to_dict(self):
        return {
            "location": self.location,
            "inventory": self.inventory,
            "flags": self.flags,
            "visited": list(self.visited),
            "stats": self.stats,
            "max_weight": self.max_weight,
            "turn": self.turn
        }

    @staticmethod
    def from_dict(data: dict):
        p = Player()
        p.location = data.get("location", "forest_entrance")
        p.inventory = data.get("inventory", [])
        p.flags = data.get("flags", {"is_night": False})
        p.visited = set(data.get("visited", []))
        p.stats = data.get("stats", {"hp": 100, "max_hp": 100, "strength": 3})
        p.max_weight = data.get("max_weight", 15)
        p.turn = data.get("turn", 0)
        return p