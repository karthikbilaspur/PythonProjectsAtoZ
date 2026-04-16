#!/usr/bin/env python3
"""Day 22 Runner: demos asyncio tools"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

def run(cmd: list[str], desc: str) -> None:
    print(f"\n=== {desc} ===")
    subprocess.run(cmd, check=False)

def main() -> None:
    print("Day 22: Asyncio & Coroutines\n")
    tmp = Path.cwd() / "day22_tmp"
    tmp.mkdir(exist_ok=True)
    (tmp / "a.txt").write_text("a")
    (tmp / "b.txt").write_text("bb")

    tests = [
        ([sys.executable, "02_sleep.py", "--delay", "0.2"], "Sleep demo"),
        ([sys.executable, "08_gather_vs_loop.py", "5"], "Gather benchmark"),
        ([sys.executable, "09_sem.py", "6", "--limit", "2"], "Semaphore"),
        ([sys.executable, "10_to_thread.py", str(tmp / "a.txt"), str(tmp / "b.txt")], "To thread"),
        ([sys.executable, "11_as_completed.py", "3"], "As completed"),
    ]

    for cmd, desc in tests:
        run(cmd, desc)

if __name__ == "__main__":
    main()