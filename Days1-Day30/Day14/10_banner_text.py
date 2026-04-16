# What it does: Center text in a * border using textwrap + string.

#!/usr/bin/env python3
import sys
import textwrap

def banner(text: str, width: int = 40):
    lines = textwrap.wrap(text, width - 4)
    border = "*" * width
    print(border)
    for line in lines:
        print(f"* {line.center(width - 4)} *")
    print(border)

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 10_banner_text.py 'Your Message'")
        sys.exit(1)
    banner(sys.argv[1])

if __name__ == "__main__":
    main()