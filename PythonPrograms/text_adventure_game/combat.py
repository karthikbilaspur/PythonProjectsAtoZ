import random
from typing import Tuple
from utils import Colors

def roll_damage(dice_str: str) -> int:
    # "1d6+1" or "2d4" or "3"
    if "d" not in dice_str:
        return int(dice_str)
    parts = dice_str.split("+")
    base = parts[0]
    bonus = int(parts[1]) if len(parts) > 1 else 0
    num, sides = base.split("d")
    total = sum(random.randint(1, int(sides)) for _ in range(int(num)))
    return total + bonus

class Combat:
    def __init__(self, world, player):
        self.world = world
        self.player = player

    def start_fight(self, enemy_id: str) -> bool:
        enemy = self.world.get_enemy(enemy_id)
        if not enemy:
            return False
        enemy_hp = enemy["hp"]
        print(f"{Colors.RED}A {enemy['name']} blocks your path!{Colors.END}")
        print(enemy["desc"])

        while enemy_hp > 0 and self.player.is_alive():
            cmd = input(f"\n{Colors.CYAN}Combat> {Colors.END}").strip().lower()
            if cmd in ["attack", "a"]:
                dmg = self.player_attack()
                enemy_hp -= dmg
                print(f"You deal {dmg} damage. Enemy HP: {max(0, enemy_hp)}")
                if enemy_hp > 0:
                    self.enemy_attack(enemy)
            elif cmd in ["run", "flee"]:
                if random.random() < 0.5:
                    print("You escape!")
                    return False
                else:
                    print("You fail to escape!")
                    self.enemy_attack(enemy)
            elif cmd in ["inventory", "i"]:
                self.show_combat_inventory()
            else:
                print("Commands: attack, run, inventory")

        if not self.player.is_alive():
            print(f"{Colors.RED}You have died.{Colors.END}")
            return False
        else:
            print(f"{Colors.GREEN}The {enemy['name']} falls!{Colors.END}")
            for loot in enemy.get("loot", []):
                self.player.add_item(loot)
                print(f"You found: {self.world.get_item(loot)['name']}")
            return True

    def player_attack(self) -> int:
        weapon = self.get_equipped_weapon()
        if not weapon:
            return roll_damage("1d4") # fists
        dmg_str = weapon.get("damage", "1d4")
        dmg = roll_damage(dmg_str)
        # Use durability
        if "uses" in weapon:
            weapon["uses"] -= 1
            if weapon["uses"] <= 0:
                print(f"{Colors.YELLOW}Your {weapon['name']} breaks!{Colors.END}")
                self.player.remove_item(weapon["id"])
        return dmg

    def enemy_attack(self, enemy: dict):
        dmg = roll_damage(enemy["damage"])
        self.player.take_damage(dmg)
        print(f"{Colors.RED}The {enemy['name']} hits you for {dmg} damage. HP: {self.player.stats['hp']}/{self.player.stats['max_hp']}{Colors.END}")

    def get_equipped_weapon(self):
        for iid in self.player.inventory:
            item = self.world.get_item(iid)
            if item and item.get("type") == "weapon":
                return item
        return None

    def show_combat_inventory(self):
        weapons = [self.world.get_item(i) for i in self.player.inventory if self.world.get_item(i).get("type") == "weapon"]
        if weapons:
            print("Weapons: " + ", ".join(w["name"] for w in weapons))
        else:
            print("You have no weapons.")