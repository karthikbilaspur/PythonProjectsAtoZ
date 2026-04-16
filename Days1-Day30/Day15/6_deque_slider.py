#  What it does: Keep last N lines in memory with collections.deque.

#!/usr/bin/env python3
import sys
from collections import deque
from pathlib import Path

def main():
    if len(sys.argv)!= 3:
        print("Usage: python 06_deque_slider.py <file.txt> <N>")
        sys.exit(1)

    n = int(sys.argv[2])
    last_n = deque(maxlen=n)
    for line in Path(sys.argv[1]).read_text(encoding='utf-8').splitlines():
        last_n.append(line)
    print(f"Last {n} lines:")
    for line in last_n:
        print(line)

if __name__ == "__main__":
    main()