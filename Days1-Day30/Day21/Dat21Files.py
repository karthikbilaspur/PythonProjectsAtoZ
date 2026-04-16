#!/usr/bin/env python3
"""Day 21 Runner: demos all context manager/descriptor tools"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

def run(cmd: list[str], desc: str) -> None:
    print(f"\n=== {desc} ===")
    subprocess.run(cmd, check=False)

def main() -> None:
    print("Day 21: Context Managers & Descriptors\n")
    tmp = Path(tempfile.mkdtemp())

    tests = [
        ([sys.executable, "01_timer.py", "--work", "0.1"], "Timer"),
        ([sys.executable, "02_cd.py", str(tmp)], "CD"),
        ([sys.executable, "03_suppress.py", str(tmp / "missing.txt")], "Suppress"),
        ([sys.executable, "07_lazyprop.py", "100"], "Lazy property"),
        ([sys.executable, "13_property.py", "5"], "Property setter"),
        ([sys.executable, "14_cached_property.py", "1000"], "Cached property"),
    ]

    for cmd, desc in tests:
        run(cmd, desc)

    print(f"\nTemp dir: {tmp}")

if __name__ == "__main__":
    main()