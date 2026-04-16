# What it does: Use re to pull all emails from text or file.

#!/usr/bin/env python3
import re
import sys
from pathlib import Path

EMAIL_RE = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 01_email_extractor.py <file.txt>")
        sys.exit(1)

    text = Path(sys.argv[1]).read_text(encoding='utf-8')
    emails = sorted(set(EMAIL_RE.findall(text)))
    for e in emails:
        print(e)
    print(f"Found {len(emails)} unique emails")

if __name__ == "__main__":
    main()