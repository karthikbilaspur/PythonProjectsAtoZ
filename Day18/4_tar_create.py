#!/usr/bin/env python3
"""Create tar.gz archive"""
import sys, tarfile

def main():
    if len(sys.argv) < 3:
        print("Usage: python 04_tar_create.py <folder> <out.tar.gz>")
        sys.exit(1)
    folder, out_tar = sys.argv[1], sys.argv[2]
    with tarfile.open(out_tar, 'w:gz') as tf:
        tf.add(folder, arcname='.')
    print(f"Created {out_tar}")

if __name__ == "__main__":
    main()