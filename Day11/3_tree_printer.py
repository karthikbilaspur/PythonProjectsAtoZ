#!/usr/bin/env python3
from pathlib import Path
import sys

def tree(root: Path, level=0):
    indent = " " * level
    print(f"{indent}{root.name}/")
    for path in sorted(root.iterdir()):
        if path.is_dir():
            tree(path, level + 1)
        else:
            print(f"{indent} {path.name}")

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 03_tree_printer.py <folder>")
        sys.exit(1)
    tree(Path(sys.argv[1]))

if __name__ == "__main__":
    main()