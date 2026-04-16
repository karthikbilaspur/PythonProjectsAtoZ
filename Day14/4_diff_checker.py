# What it does: Show line-by-line diff of two files with difflib.

#!/usr/bin/env python3
import difflib
import sys
from pathlib import Path

def main():
    if len(sys.argv)!= 3:
        print("Usage: python 04_diff_checker.py <old.txt> <new.txt>")
        sys.exit(1)

    old = Path(sys.argv[1]).read_text(encoding='utf-8').splitlines()
    new = Path(sys.argv[2]).read_text(encoding='utf-8').splitlines()

    diff = difflib.unified_diff(old, new, fromfile=sys.argv[1], tofile=sys.argv[2], lineterm="")
    for line in diff:
        print(line)

if __name__ == "__main__":
    main()