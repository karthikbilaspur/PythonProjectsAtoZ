# What it does: Count words ignoring punctuation via string.

#!/usr/bin/env python3
import string
import sys
from collections import Counter
from pathlib import Path

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 09_word_frequency.py <file.txt>")
        sys.exit(1)

    text = Path(sys.argv[1]).read_text(encoding='utf-8').lower()
    text = text.translate(str.maketrans('', '', string.punctuation))
    words = text.split()
    counts = Counter(words)
    for word, n in counts.most_common(10):
        print(f"{word}: {n}")

if __name__ == "__main__":
    main()