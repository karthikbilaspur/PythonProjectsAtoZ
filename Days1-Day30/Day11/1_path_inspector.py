2_#!/usr/bin/env python3
from pathlib import Path
import sys

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 01_path_inspector.py <path>")
        sys.exit(1)

    path = Path(sys.argv[1])
    print(f"Absolute: {path.resolve()}")
    print(f"Parent: {path.parent}")
    print(f"Name: {path.name}")
    print(f"Suffix: {path.suffix}")
    print(f"Exists: {path.exists()}")
    if path.is_file():
        print(f"Size: {path.stat().st_size / 1024:.2f} KB")
    if path.is_dir():
        count = sum(1 for _ in path.iterdir())
        print(f"Items: {count}")

if __name__ == "__main__":
    main()