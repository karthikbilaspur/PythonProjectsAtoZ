import os
import sys
import time
import json
from config import ENABLE_SOUND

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
        for attr in Colors.__dict__:
            if not attr.startswith('_'):
                setattr(Colors, attr, '')

if os.name == 'nt':
    os.system('color')

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def play_sound(success: bool):
    """Basic sound using winsound on Windows, bell char otherwise"""
    if not ENABLE_SOUND:
        return
    try:
        if os.name == 'nt':
            import winsound
            freq = 1000 if success else 400
            winsound.Beep(freq, 200)
        else:
            print('\a', end='', flush=True)
    except:
        pass

def ensure_data_dir():
    from config import DATA_DIR, QUESTIONS_DIR
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(QUESTIONS_DIR, exist_ok=True)

def load_json(path: str) -> dict:
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_json(path: str, data: dict):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)

def timed_input(prompt: str, timeout: int):
    """Input with timeout. Returns (value, timed_out_bool)"""
    if timeout <= 0:
        return input(prompt).strip(), False

    print(f"{Colors.YELLOW}Time: {timeout}s{Colors.END}")
    start = time.time()
    val = input(prompt).strip()
    elapsed = time.time() - start
    if elapsed > timeout:
        print(f"{Colors.RED}Time's up!{Colors.END}")
        return "", True
    return val, False