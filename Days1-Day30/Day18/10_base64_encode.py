#!/usr/bin/env python3
"""Base64 encode file to text"""
import sys, base64

def main():
    if len(sys.argv) < 2:
        print("Usage: python 10_base64_encode.py <file>")
        sys.exit(1)
    with open(sys.argv[1], 'rb') as f:
        encoded = base64.b64encode(f.read())
    print(encoded.decode('ascii'))

if __name__ == "__main__":
    main()