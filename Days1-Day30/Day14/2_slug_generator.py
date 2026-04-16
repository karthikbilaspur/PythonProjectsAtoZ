# What it does: Convert "Hello World!" to hello-world with string.

#!/usr/bin/env python3
import string
import sys

def slugify(text: str) -> str:
    text = text.lower()
    allowed = string.ascii_lowercase + string.digits + " -"
    text = "".join(c for c in text if c in allowed)
    text = "-".join(text.split())
    return text.strip("-")

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 02_slug_generator.py 'Hello World!'")
        sys.exit(1)
    print(slugify(sys.argv[1]))

if __name__ == "__main__":
    main()