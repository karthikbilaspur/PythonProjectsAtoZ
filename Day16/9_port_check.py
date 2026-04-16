#!/usr/bin/env python3
"""Test if host:port is open"""
import sys, socket

def main():
    if len(sys.argv) < 3:
        print("Usage: python 09_port_check.py <host> <port>")
        sys.exit(1)
    host, port = sys.argv[1], int(sys.argv[2])
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(3)
    result = sock.connect_ex((host, port))
    sock.close()
    print("Open" if result == 0 else "Closed")

if __name__ == "__main__":
    main()