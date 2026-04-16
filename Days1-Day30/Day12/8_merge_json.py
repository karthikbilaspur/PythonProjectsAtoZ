# What it does: Merge two JSON files. Lists concatenate, dicts update.

#!/usr/bin/env python3
import json
import sys
from pathlib import Path

def merge(a, b):
    if isinstance(a, dict) and isinstance(b, dict):
        return {**a, **b}
    if isinstance(a, list) and isinstance(b, list):
        return a + b
    return b

def main():
    if len(sys.argv)!= 4:
        print("Usage: python 08_merge_json.py <a.json> <b.json> <out.json>")
        sys.exit(1)

    a = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    b = json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))
    result = merge(a, b)
    Path(sys.argv[3]).write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(f"Merged into {sys.argv[3]}")

if __name__ == "__main__":
    main()