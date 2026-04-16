#What it does: Create default config file if it doesn't exist.

#!/usr/bin/env python3
import configparser
import sys
from pathlib import Path

def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("config.ini")
    if path.exists():
        print(f"{path} already exists")
        return

    cfg = configparser.ConfigParser()
    cfg['app'] = {'name': 'MyApp', 'debug': 'false'}
    cfg['db'] = {'host': 'localhost', 'port': '5432'}

    with path.open('w', encoding='utf-8') as f:
        cfg.write(f)
    print(f"Created {path}")

if __name__ == "__main__":
    main()