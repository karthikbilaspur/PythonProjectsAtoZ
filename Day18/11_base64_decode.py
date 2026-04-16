#!/usr/bin/env python3
"""Base64 decode text to file"""
import sys, base64

def main():
    if len(sys.argv) < 3:
        print("Usage: python 11_base64_decode.py <encoded.txt> <out_file>")
        sys.exit(1)
    with open(sys.argv[1], 'r') as f:
        data = base64.b64decode(f.read())
    with open(sys.argv[2], 'wb') as f:
        f.write(data)
    print(f"Decoded to {sys.argv[2]}")

if __name__ == "__main__":
    main()