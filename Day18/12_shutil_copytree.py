#!/usr/bin/env python3
"""Copy entire directory tree"""
import sys, shutil
from pathlib import Path

def main():
    if len(sys.argv) < 3:
        print("Usage: python 12_shutil_copytree.py <src_dir> <dst_dir>")
        sys.exit(1)
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    print(f"Copied {src} to {dst}")

if __name__ == "__main__":
    main()