"""
Day 10 Program 4: JSON Config + Error Handling + Defaults
Explanation: Real apps need config files. json.load reads settings.json. We wrap in try/except
for FileNotFoundError and json.JSONDecodeError. If file missing or corrupt, we fall back
to DEFAULT_CONFIG. This makes your program resilient. os.path.exists checks before opening.
"""
import json
import os

DEFAULT_CONFIG = {
    "debug": False,
    "port": 8000,
    "db_url": "sqlite:///default.db",
    "retries": 3
}

def load_config(path="settings.json"):
    # Check if file exists before trying to open
    if not os.path.exists(path):
        print(f"Warning: {path} not found. Using defaults.")
        return DEFAULT_CONFIG.copy() # Copy so caller can't mutate default

    try:
        with open(path, 'r') as f:
            user_config = json.load(f) # May raise JSONDecodeError
        # Merge user config over defaults: user values override defaults
        config = DEFAULT_CONFIG.copy()
        config.update(user_config)
        return config
    except json.JSONDecodeError as e:
        print(f"Error: {path} is not valid JSON. {e}. Using defaults.")
        return DEFAULT_CONFIG.copy()
    except Exception as e:
        print(f"Unexpected error loading config: {e}. Using defaults.")
        return DEFAULT_CONFIG.copy()

def save_config(config, path="settings.json"):
    # Write config back to file with nice formatting
    with open(path, 'w') as f:
        json.dump(config, f, indent=4)

if __name__ == "__main__":
    cfg = load_config()
    print("Loaded config:")
    for k, v in cfg.items():
        print(f" {k}: {v}")