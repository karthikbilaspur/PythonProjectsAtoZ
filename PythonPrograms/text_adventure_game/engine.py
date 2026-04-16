from typing import List, Dict
from utils import Colors, clear_screen, wrap_text, save_json, fuzzy_match, render_map
from world import World
from player import Player
from combat import Combat

class GameEngine:
    def __init__(self):
        self.world = World()
        self.player = Player()
        self.running = True
        self.combat = Combat(self.world, self.player)
        self.synonyms = {
            "get": "take", "grab": "take", "pick": "take",
            "walk": "go", "move": "go", "enter": "go",
            "n": "go north", "s": "go south", "e": "go east", "w": "go west",
            "u": "go up", "d": "go down",
            "look": "examine", "l": "examine", "inspect": "examine", "read": "examine", "x": "examine",
            "talk": "talk", "speak": "talk", "ask": "talk",
            "i": "inventory", "inv": "inventory",
            "h": "help"
        }

    def start(self):
        clear_screen()
        print(f"{Colors.BOLD}The Lantern of Aethel{Colors.END}")
        print("Type 'help' for commands. Type 'quit' to exit.\n")
        self.look()
        while self.running and self.player.is_alive():
            self.player.turn += 1
            self.check_time()
            self.check_random_encounter()
            try:
                raw = input(f"\n{Colors.CYAN}> {Colors.END}").strip()
                if raw:
                    self.parse(raw)
            except (KeyboardInterrupt, EOFError):
                print(f"\n{Colors.YELLOW}Goodbye.{Colors.END}")
                self.running = False
        if not self.player.is_alive():
            print(f"\n{Colors.RED}You are dead. Load a save or quit.{Colors.END}")
            if input("Load? y/n: ").lower() == 'y':
                self.load()

    def parse(self, line: str):
        parts = line.lower().split()
        if not parts:
            return
        cmd = parts[0]
        if cmd in self.synonyms:
            expanded = self.synonyms[cmd].split()
            parts = expanded + parts[1:]
        verb = parts[0]
        args = parts[1:]

        if verb == "quit":
            self.running = False
        elif verb == "help":
            self.show_help()
        elif verb == "look":
            self.look()
        elif verb == "go":
            self.go(args)
        elif verb == "take":
            self.take(args)
        elif verb == "inventory":
            self.show_inventory()
        elif verb == "examine":
            self.examine(args)
        elif verb == "use":
            self.use(args)
        elif verb == "talk":
            self.talk(args)
        elif verb == "craft":
            self.craft(args)
        elif verb == "map":
            self.show_map()
        elif verb == "hint":
            self.give_hint()
        elif verb == "save":
            self.save()
        elif verb == "load":
            self.load()
        elif verb == "score":
            self.show_score()
        else:
            # Fuzzy match verb
            all_verbs = ["go", "take", "examine", "use", "talk", "inventory", "look", "craft", "map", "hint"]
            match = fuzzy_match(verb, all_verbs)
            if match!= verb:
                print(f"{Colors.YELLOW}Did you mean '{match}'?{Colors.END}")
            else:
                print(f"{Colors.YELLOW}You can't '{verb}' here. Try 'help'.{Colors.END}")

    def show_help(self):
        print(wrap_text("Commands: look/l, go [dir]/n s e w, take [item], inventory/i, examine/x [thing], use [item] on [target], talk to [name], craft [item], map, hint, save, load, score, quit"))
        print(f"HP: {self.player.stats['hp']}/{self.player.stats['max_hp']} | Weight: {self.player.get_weight(self.world)}/{self.player.max_weight}")

    def check_time(self):
        if self.player.turn > 0 and self.player.turn % 20 == 0:
            self.player.set_flag("is_night", not self.player.check_flag("is_night"))
            t = "night" if self.player.check_flag("is_night") else "day"
            print(f"{Colors.MAGENTA}It becomes {t}.{Colors.END}")

    def check_random_encounter(self):
        room = self.world.get_room(self.player.location)
        if not room:
            return
        for eid, enemy in self.world.enemies.items():
            if enemy.get("spawns_if", {}).get("room") == room["id"]:
                if self.player.check_flag(enemy["spawns_if"]["flag"]):
                    if random.random() < 0.2:
                        self.combat.start_fight(eid)
                        break

    def look(self):
        room = self.world.get_room(self.player.location)
        if not room:
            print(f"{Colors.RED}You are nowhere.{Colors.END}")
            return

        is_night = self.player.check_flag("is_night")
        is_first = room["id"] not in self.player.visited

        print(f"{Colors.BOLD}{room['name']}{Colors.END}")
        desc_key = "desc_night" if is_night and "desc_night" in room else "desc"
        desc = room[desc_key]
        if is_first and "desc_first" in room:
            desc += " " + room["desc_first"]
            self.player.visited.add(room["id"])
        print(wrap_text(desc))

        # Conditional descriptions
        for cond in room.get("desc_conditions", []):
            if "if_flag" in cond and self.player.check_flag(cond["if_flag"]):
                print(wrap_text(cond["desc"]))
            if "if_not_flag" in cond and not self.player.check_flag(cond["if_not_flag"]):
                print(wrap_text(cond["desc_add"]))

        items_here = [i["name"] for i in self.world.get_items_in_room(room["id"]) if i["id"] not in self.player.inventory]
        if items_here:
            print(f"{Colors.YELLOW}You see: {', '.join(items_here)}.{Colors.END}")

        npcs_here = [n["name"] for n in self.world.get_npcs_in_room(room["id"], is_night)]
        if npcs_here:
            print(f"{Colors.MAGENTA}Here: {', '.join(npcs_here)}.{Colors.END}")

        exits = list(room.get("exits", {}).keys())
        if exits:
            print(f"Exits: {', '.join(exits)}")

    def go(self, args: List[str]):
        if not args:
            print("Go where?")
            return
        direction = args[0]
        room = self.world.get_room(self.player.location)

        if not self._check_flags_required(room.get("flags_required", {})):
            return

        if direction in room.get("exits_blocked", {}):
            block = room["exits_blocked"][direction]
            if not self.player.check_flag(block["flag_needed"]):
                print(f"{Colors.RED}{block['blocked_msg']}{Colors.END}")
                return

        if direction not in room.get("exits", {}):
            print(f"{Colors.YELLOW}You can't go {direction} from here.{Colors.END}")
            return

        if "puzzle" in room and room["puzzle"].get("trigger") == "enter down" and direction == "down":
            if not self._run_puzzle(room["puzzle"]):
                return

        new_room_id = room["exits"][direction]
        self.player.location = new_room_id
        new_room = self.world.get_room(new_room_id)
        if new_room:
            for k, v in new_room.get("flags_set_on_enter", {}).items():
                self.player.set_flag(k, v)
        self.look()

    def take(self, args: List[str]):
        if not args:
            print("Take what?")
            return
        target = " ".join(args)
        room = self.world.get_room(self.player.location)
        for item_id in room.get("items", []):
            item = self.world.get_item(item_id)
            if item and item["name"] == target and item.get("can_take", False):
                if item_id in self.player.inventory:
                    print("You already have it.")
                    return
                if not self.player.can_carry(item_id, self.world):
                    print(f"{Colors.RED}It's too heavy. Drop something first.{Colors.END}")
                    return
                self.player.add_item(item_id)
                print(f"You take the {item['name']}.")
                for k, v in item.get("flags_set_on_take", {}).items():
                    self.player.set_flag(k, v)
                # Handle item_take puzzles
                if "puzzle" in room and room["puzzle"].get("trigger") == "take ember_seed" and item_id == "ember_seed":
                    self._run_puzzle(room["puzzle"])
                return
        # Check containers in room
        for iid in room.get("items", []):
            item = self.world.get_item(iid)
            if item and item.get("type") == "container":
                for sub_id in item.get("contains", []):
                    sub = self.world.get_item(sub_id)
                    if sub and sub["name"] == target:
                        if not self.player.can_carry(sub_id, self.world):
                            print(f"{Colors.RED}It's too heavy.{Colors.END}")
                            return
                        self.player.add_item(sub_id)
                        item["contains"].remove(sub_id)
                        print(f"You take the {sub['name']} from the {item['name']}.")
                        return
        print(f"{Colors.YELLOW}You don't see '{target}' here.{Colors.END}")

    def show_inventory(self):
        if not self.player.inventory:
            print("You are carrying nothing.")
            return
        print(f"{Colors.BOLD}You are carrying: ({self.player.get_weight(self.world)}/{self.player.max_weight} weight){Colors.END}")
        for iid in self.player.inventory:
            item = self.world.get_item(iid)
            if item:
                line = f" - {item['name']}"
                if item.get("type") == "container":
                    inside = [self.world.get_item(c)["name"] for c in item.get("contains", [])]
                    if inside:
                        line += f" (contains: {', '.join(inside)})"
                if "uses" in item:
                    line += f" [{item['uses']} uses]"
                print(line)

    def examine(self, args: List[str]):
        if not args:
            self.look()
            return
        target = " ".join(args)
        # Check inventory and containers
        for iid in self.player.inventory:
            item = self.world.get_item(iid)
            if item and item["name"] == target:
                text = item.get("examine_text", item["desc"])
                print(wrap_text(text))
                if item.get("type") == "container":
                    inside = [self.world.get_item(c)["name"] for c in item.get("contains", [])]
                    if inside:
                        print(f"Inside you see: {', '.join(inside)}")
                for k, v in item.get("flags_set_on_examine", {}).items():
                    self.player.set_flag(k, v)
                return
            # Check inside containers
            if item and item.get("type") == "container":
                for sub_id in item.get("contains", []):
                    sub = self.world.get_item(sub_id)
                    if sub and sub["name"] == target:
                        print(wrap_text(sub.get("examine_text", sub["desc"])))
                        return
        # Check room items
        room = self.world.get_room(self.player.location)
        for iid in room.get("items", []):
            item = self.world.get_item(iid)
            if item and item["name"] == target:
                print(wrap_text(item.get("examine_text", item["desc"])))
                return
        print(f"{Colors.YELLOW}You see no '{target}' here.{Colors.END}")

    def use(self, args: List[str]):
        if not args:
            print("Use what?")
            return
        item_name = args[0]
        target_name = args[2] if len(args) >= 3 and args[1] == "on" else None
        item_id = self._find_item_id_by_name(item_name)
        if not item_id or not self.player.has_item(item_id):
            print(f"You don't have a {item_name}.")
            return

        room = self.world.get_room(self.player.location)
        if "puzzle" in room and room["puzzle"].get("trigger", "").startswith("use"):
            if item_name in room["puzzle"]["trigger"]:
                self._run_puzzle(room["puzzle"])
                return
        print(f"Nothing happens.")

    def talk(self, args: List[str]):
        if not args or args[0]!= "to" or len(args) < 2:
            print("Talk to whom? Try 'talk to ferryman'")
            return
        npc_name = " ".join(args[1:])
        room = self.world.get_room(self.player.location)
        for npc_id in room.get("npcs", []):
            npc = self.world.get_npc(npc_id)
            if npc and npc["name"].lower() == npc_name.lower():
                if "requires_flag" in npc and not self._check_flags_required(npc["requires_flag"]):
                    print(wrap_text(npc.get("desc_hidden", "They do not respond.")))
                    return
                self.run_dialogue(npc)
                return
        print(f"There is no '{npc_name}' here.")

    def run_dialogue(self, npc: dict):
        if "dialogue" not in npc:
            # Fallback old system
            topic = input("About what? ").strip().lower()
            text = npc.get("topics", {}).get(topic, "...")
            print(f"{Colors.MAGENTA}{npc['name']} says: {Colors.END}{wrap_text(text)}")
            return

        dlg = npc["dialogue"]
        node_id = dlg["start"]
        while node_id:
            node = dlg["nodes"][node_id]
            print(f"\n{Colors.MAGENTA}{npc['name']}: {Colors.END}{wrap_text(node['text'])}")
            if "set_flag" in node:
                self.player.set_flag(node["set_flag"])
            if "action" in node:
                if node["action"] == "take_item":
                    self.player.add_item(node["item"])
                    print(f"{Colors.GREEN}You receive: {self.world.get_item(node['item'])['name']}{Colors.END}")

            opts = node.get("options", [])
            if not opts:
                break
            for i, opt in enumerate(opts, 1):
                print(f" {i}. {opt['text']}")
            choice = input("Choose: ").strip()
            try:
                idx = int(choice) - 1
                if 0 <= idx < len(opts):
                    opt = opts[idx]
                    if "check_item" in opt and not self.player.has_item(opt["check_item"]):
                        node_id = opt.get("fail", None)
                    elif "requires_flag" in opt and not self.player.check_flag(opt["requires_flag"]):
                        print("They shake their head.")
                        continue
                    else:
                        node_id = opt.get("next") or opt.get("success")
                else:
                    print("Invalid choice.")
            except:
                if "puzzle" in node:
                    if choice == node["puzzle"]["answer"]:
                        self.player.set_flag(node["puzzle"]["success_flag"])
                        print(f"{Colors.GREEN}{node['puzzle']['success_text']}{Colors.END}")
                    node_id = None
                else:
                    print("Invalid choice.")

    def craft(self, args: List[str]):
        if not args:
            print("Craft what? Try 'craft torch'")
            return
        target = " ".join(args)
        for recipe in self.world.recipes:
            if recipe["name"] == target:
                if all(self.player.has_item(i) for i in recipe["requires"]):
                    for i in recipe["consumes"]:
                        self.player.remove_item(i)
                    self.player.add_item(recipe["result"])
                    print(f"{Colors.GREEN}{recipe['text']}{Colors.END}")
                    print(f"You made: {self.world.get_item(recipe['result'])['name']}")
                    return
                else:
                    need = [self.world.get_item(i)["name"] for i in recipe["requires"] if not self.player.has_item(i)]
                    print(f"You need: {', '.join(need)}")
                    return
        print(f"You don't know how to craft '{target}'.")

    def show_map(self):
        print(render_map(self.world.rooms, self.player.visited, self.player.location))

    def give_hint(self):
        room = self.world.get_room(self.player.location)
        if "puzzle" in room:
            p = room["puzzle"]
            if p["type"] == "burden_check":
                need = [self.world.get_item(i)["name"] for i in p["check_inventory"]]
                print(f"{Colors.YELLOW}Hint: The door wants you to carry something heavy, like {', '.join(need)}.{Colors.END}")
            elif p["type"] == "light_puzzle":
                print(f"{Colors.YELLOW}Hint: This place is too dark. A steady light might