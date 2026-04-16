# What it does: Flatten multiple lists/files into one stream with itertools.chain.

#!/usr/bin/env python3
import sys
from itertools import chain
from pathlib import Path

def main():
    if len(sys.argv) < 2:
        print("Usage: python 03_chain_iterables.py <file1> <file2>...")
        sys.exit(1)

    all_lines = chain.from_iterable(Path(f).read_text(encoding='utf-8').splitlines() for f in sys.argv[1:])
    for i, line in enumerate(all_lines, 1):
        print(f"{i}: {line}")

if __name__ == "__main__":
    main()