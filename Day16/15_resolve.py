#!/usr/bin/env python3
"""DNS resolve hostname to IP"""
import sys, socket

def main():
    if len(sys.argv) < 2:
        print("Usage: python 15_resolve.py <host>")
        sys.exit(1)
    host = sys.argv[1]
    try:
        ip = socket.gethostbyname(host)
        print(f"{host} -> {ip}")
    except socket.gaierror:
        print(f"Could not resolve {host}")

if __name__ == "__main__":
    main()