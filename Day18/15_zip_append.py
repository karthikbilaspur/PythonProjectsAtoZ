#!/usr/bin/env python3
"""Append file to existing zip"""
import sys, zipfile

def main():
    if len(sys.argv) < 3:
        print("Usage: python 15_zip_append.py <file.zip> <file_to_add>")
        sys.exit(1)
    zip_path, file_path = sys.argv[1], sys.argv[2]
    with zipfile.ZipFile(zip_path, 'a') as zf:
        zf.write(file_path)
    print(f"Added {file_path} to {zip_path}")

if __name__ == "__main__":
    main()