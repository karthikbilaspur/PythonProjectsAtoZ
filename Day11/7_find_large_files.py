#!/usr/bin/env python3
from pathlib import Path
import sys

def main():
    if len(sys.argv) < 2:
        print("Usage: python 07_find_large_files.py <folder> [min_mb]")
        sys.exit(1)

    folder = Path(sys.argv[1])
    min_mb = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    min_bytes = min_mb * 1_048_576

    for file in folder.rglob('*'):
        if file.is_file() and file.stat().st_size > min_bytes:
            size_mb = file.stat().st_size / 1_048_576
            print(f"{size_mb:.2f} MB {file}")

if __name__ == "__main__":
    main()
