#!/usr/bin/env python3
"""Extract zip archive"""
import sys, zipfile

def main():
    if len(sys.argv) < 3:
        print("Usage: python 02_zip_extract.py <file.zip> <dest_dir>")
        sys.exit(1)
    zip_path, dest = sys.argv[1], sys.argv[2]
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(dest)
    print(f"Extracted to {dest}")

if __name__ == "__main__":
    main()