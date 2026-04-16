#  What it does: Safely load .pkl and print type + preview.

#!/usr/bin/env python3
import pickle
import sys
from pathlib import Path

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 09_pickle_inspect.py <file.pkl>")
        sys.exit(1)

    data = pickle.loads(Path(sys.argv[1]).read_bytes())
    print(f"Type: {type(data)}")
    if isinstance(data, (list, tuple, set)):
        print(f"Length: {len(data)}")
        print(f"Preview: {list(data)[:5]}")
    elif isinstance(data, dict):
        print(f"Keys: {list(data.keys())[:10]}")
    else:
        print(f"Value: {data}")

if __name__ == "__main__":
    main()
    