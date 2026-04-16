#!/usr/bin/env python3
"""List contents of zip without extracting"""
import sys, zipfile
from datetime import datetime

def main():
    if len(sys.argv) < 2:
        print("Usage: python 03_zip_list.py <file.zip>")
        sys.exit(1)
    with zipfile.ZipFile(sys.argv[1]) as zf:
        print(f"{'Name':<40} {'Size':>10} {'Modified'}")
        for info in zf.infolist():
            dt = datetime(*info.date_time)
            print(f"{info.filename:<40} {info.file_size:>10} {dt}")

if __name__ == "__main__":
    main()