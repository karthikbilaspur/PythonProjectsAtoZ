# What it does: Load settings.ini and print all sections/keys.

#!/usr/bin/env python3
import configparser
import sys
from pathlib import Path

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 03_config_reader.py <settings.ini>")
        sys.exit(1)

    cfg = configparser.ConfigParser()
    cfg.read(sys.argv[1], encoding='utf-8')

    for section in cfg.sections():
        print(f"[{section}]")
        for key, val in cfg.items(section):
            print(f"{key} = {val}")
        print()

if __name__ == "__main__":
    main()