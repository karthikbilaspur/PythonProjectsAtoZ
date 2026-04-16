import os
import json
import sys
from difflib import get_close_matches

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    CYAN = '\033[96m'
    MAGENTA = '\033[95m'
    BOLD = '\033[1m'
    END = '\033[0m'

    @staticmethod
    def disable():
        for attr in list(Colors.__dict__.keys()):
            if not attr.startswith('_'):
                setattr(Colors, attr, '')

if os.name == 'nt':
    os.system('color')

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def load_json(path: str):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"{Colors.RED}Missing file: {path}{Colors.END}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"{Colors.RED}Bad JSON in {path}: {e}{Colors.END}")
        sys.exit(1)

def save_json(path: str, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)

def wrap_text(text: str, width: int = 80):
    words = text.split()
    lines = []
    line = []
    length = 0
    for w in words:
        if length + len(w) + 1 > width:
            lines.append(' '.join(line))
            line = [w]
            length = len(w)
        else:
            line.append(w)
            length += len(w) + 1
    if line:
        lines.append(' '.join(line))
    return '\n'.join(lines)

def fuzzy_match(word: str, options: list, cutoff=0.6) -> str:
    matches = get_close_matches(word, options, n=1, cutoff=cutoff)
    return matches[0] if matches else word

def render_map(rooms: dict, visited: set, current: str) -> str:
    # Simple text map of visited rooms
    lines = [f"{Colors.BOLD}Map:{Colors.END}"]
    for rid in visited:
        room = rooms.get(rid)
        if room:
            mark = ">" if rid == current else " "
            lines.append(f" {mark} {room['name']}")
    return "\n".join(lines)