#!/usr/bin/env python3
"""Extract tar.gz archive"""
import sys, tarfile

def main():
    if len(sys.argv) < 3:
        print("Usage: python 05_tar_extract.py <file.tar.gz> <dest_dir>")
        sys.exit(1)
    tar_path, dest = sys.argv[1], sys.argv[2]
    with tarfile.open(tar_path) as tf:
        tf.extractall(dest)
    print(f"Extracted to {dest}")

if __name__ == "__main__":
    main()