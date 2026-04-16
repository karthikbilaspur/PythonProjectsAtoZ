#!/usr/bin/env python3
"""Generate safe password using secrets"""
import sys, secrets, string

def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 16
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
    pwd = ''.join(secrets.choice(alphabet) for _ in range(n))
    print(pwd)

if __name__ == "__main__":
    main()