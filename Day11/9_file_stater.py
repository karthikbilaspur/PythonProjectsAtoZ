#!/usr/bin/env python3
import shutil
import sys
from pathlib import Path

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 09_file_sorter.py <folder>")
        sys.exit(1)

    folder = Path(sys.argv[1])
    for file in folder.iterdir():
        if file.is_file() and file.suffix:
            target_dir = folder / file.suffix[1:].lower()
            target_dir.mkdir(exist_ok=True)
            shutil.move(str(file), target_dir / file.name)
            print(f"Moved {file.name} -> {target_dir.name}/")

if __name__ == "__main__":
    main()
