#!/usr/bin/env python3
"""Create a zip archive from a folder"""
import sys, zipfile, os
from pathlib import Path

def main():
    if len(sys.argv) < 3:
        print("Usage: python 01_zip_create.py <folder> <out.zip>")
        sys.exit(1)
    folder, out_zip = sys.argv[1], sys.argv[2]
    with zipfile.ZipFile(out_zip, 'w', zipfile.ZIP_DEFLATED) as zf:
        for file in Path(folder).rglob('*'):
            if file.is_file():
                zf.write(file, file.relative_to(folder))
    print(f"Created {out_zip}")

if __name__ == "__main__":
    main()