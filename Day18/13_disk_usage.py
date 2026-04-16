#!/usr/bin/env python3
"""Show folder sizes"""
import sys, os
from pathlib import Path

def dir_size(path):
    return sum(f.stat().st_size for f in Path(path).rglob('*') if f.is_file())

def main():
    root = sys.argv[1] if len(sys.argv) > 1 else '.'
    sizes = []
    for item in Path(root).iterdir():
        if item.is_dir():
            sizes.append((item.name + '/', dir_size(item)))
        else:
            sizes.append((item.name, item.stat().st_size))

    for name, size in sorted(sizes, key=lambda x: x[1], reverse=True):
        mb = size / 1024 / 1024
        print(f"{name:<40} {mb:>8.2f} MB")

if __name__ == "__main__":
    main()