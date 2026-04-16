# What it does: Find closest match to user typo from a list using difflib.

#!/usr/bin/env python3
import difflib
import sys

WORDS = ["python", "java", "javascript", "rust", "go", "typescript", "kotlin"]

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 07_fuzzy_matcher.py 'pythn'")
        sys.exit(1)

    query = sys.argv[1]
    matches = difflib.get_close_matches(query, WORDS, n=3, cutoff=0.6)
    print(f"Query: {query}")
    print(f"Did you mean: {matches or 'No close match'}")

if __name__ == "__main__":
    main()