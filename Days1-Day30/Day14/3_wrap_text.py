#What it does: Wrap long paragraph to 60 chars with textwrap.fill.

#!/usr/bin/env python3
import textwrap
import sys
from pathlib import Path

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 03_wrap_text.py <file.txt>")
        sys.exit(1)

    text = Path(sys.argv[1]).read_text(encoding='utf-8')
    print(textwrap.fill(text, width=60))

if __name__ == "__main__":
    main()