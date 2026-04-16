# What it does: Top N words in a file using collections.Counter.


#!/usr/bin/env python3
import sys
from collections import Counter
from pathlib import Path

def main():
    if len(sys.argv)!= 3:
        print("Usage: python 01_counter_words.py <file.txt> <N>")
        sys.exit(1)

    text = Path(sys.argv[1]).read_text(encoding='utf-8').lower()
    words = ''.join(c if c.isalnum() else ' ' for c in text).split()
    for word, n in Counter(words).most_common(int(sys.argv[2])):
        print(f"{word}: {n}")

if __name__ == "__main__":
    main()
