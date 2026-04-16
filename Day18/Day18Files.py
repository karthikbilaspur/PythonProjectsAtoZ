#!/usr/bin/env python3
"""Day 18 Runner: demos file/archive tools"""
import subprocess, sys, tempfile, os
from pathlib import Path

def setup_demo():
    tmp = Path(tempfile.mkdtemp())
    (tmp / "data").mkdir()
    (tmp / "data" / "a.txt").write_text("hello")
    (tmp / "data" / "b.txt").write_text("world")
    (tmp / "data" / "b_copy.txt").write_text("world")
    return tmp

def main():
    print("Day 18: Files, Archives & Compression\n")
    demo_dir = setup_demo()
    print(f"Demo folder: {demo_dir}")

    tests = [
        (["python", "01_zip_create.py", str(demo_dir/"data"), str(demo_dir/"test.zip")], "Create zip"),
        (["python", "03_zip_list.py", str(demo_dir/"test.zip")], "List zip"),
        (["python", "08_hash_sha256.py", str(demo_dir/"data"/"a.txt")], "Hash file"),
        (["python", "09_hash_compare.py", str(demo_dir/"data"/"b.txt"), str(demo_dir/"data"/"b_copy.txt")], "Compare files"),
        (["python", "13_disk_usage.py", str(demo_dir)], "Disk usage"),
        (["python", "14_find_dupes.py", str(demo_dir/"data")], "Find duplicates"),
    ]

    for cmd, desc in tests:
        print(f"\n=== {desc} ===")
        subprocess.run(cmd)

    print(f"\nDemo files left in {demo_dir}")

if __name__ == "__main__":
    main()