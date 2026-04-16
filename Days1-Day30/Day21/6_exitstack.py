#!/usr/bin/env python3
"""Demo ExitStack to manage multiple files."""
from __future__ import annotations

import argparse
import contextlib
from pathlib import Path

def main() -> None:
    parser = argparse.ArgumentParser(description="Open N files with ExitStack")
    parser.add_argument("files", nargs="+", type=Path, help="Files to open")
    args = parser.parse_args()

    with contextlib.ExitStack() as stack:
        files = [stack.enter_context(p.open("w")) for p in args.files]
        for i, f in enumerate(files):
            f.write(f"File {i}\n")
        print(f"Opened {len(files)} files. All will close on exit.")

if __name__ == "__main__":
    main()