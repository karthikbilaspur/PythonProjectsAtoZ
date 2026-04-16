#!/usr/bin/env python3
import shutil
import sys
from pathlib import Path

def main():
    if len(sys.argv)!= 3:
        print("Usage: python 05_zip_archiver.py <folder> <output_name>")
        sys.exit(1)

    folder, output = Path(sys.argv[1]), sys.argv[2]
    archive = shutil.make_archive(output, 'zip', folder)
    print(f"Created archive: {archive}")

if __name__ == "__main__":
    main()
