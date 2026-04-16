# What it does: Regex check for upper, lower, digit, symbol.

#!/usr/bin/env python3
import re
import sys

def check(pwd: str):
    checks = {
        "length >= 8": len(pwd) >= 8,
        "lowercase": bool(re.search(r'[a-z]', pwd)),
        "uppercase": bool(re.search(r'[A-Z]', pwd)),
        "digit": bool(re.search(r'\d', pwd)),
        "symbol": bool(re.search(r'[^a-zA-Z0-9]', pwd)),
    }
    for name, ok in checks.items():
        print(f"{name}: {'OK' if ok else 'FAIL'}")
    print(f"Strength: {sum(checks.values())}/5")

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 05_password_strength.py 'YourPwd'")
        sys.exit(1)
    check(sys.argv[1])

if __name__ == "__main__":
    main()