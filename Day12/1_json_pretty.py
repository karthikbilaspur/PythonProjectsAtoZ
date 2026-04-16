#What it does: Read messy JSON and print it indented + sorted keys.

#!/usr/bin/env python3
import json
import sys
from pathlib import Path

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 01_json_pretty.py <file.json>")
        sys.exit(1)

    data = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    print(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False))

if __name__ == "__main__":
    main()