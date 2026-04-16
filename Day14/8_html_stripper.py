# What it does: Remove <tags> using regex.

#!/usr/bin/env python3
import re
import sys
from pathlib import Path

TAG_RE = re.compile(r'<[^>]+>')

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 08_html_stripper.py <file.html>")
        sys.exit(1)

    html = Path(sys.argv[1]).read_text(encoding='utf-8')
    text = TAG_RE.sub('', html)
    text = re.sub(r'\n\s*\n', '\n\n', text) # collapse blank lines
    print(text.strip())

if __name__ == "__main__":
    main()