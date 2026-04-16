#What it does: Check if file is valid JSON and report line/col of error.

#!/usr/bin/env python3
import json
import sys
from pathlib import Path

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 05_json_validate.py <file.json>")
        sys.exit(1)

    try:
        json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
        print("Valid JSON")
    except json.JSONDecodeError as e:
        print(f"Invalid JSON at line {e.lineno}, col {e.colno}: {e.msg}")

if __name__ == "__main__":
    main()