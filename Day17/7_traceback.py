#!/usr/bin/env python3
"""Pretty print traceback on exception"""
import traceback

def risky():
    return 1 / 0

def main():
    try:
        risky()
    except Exception:
        print("Caught exception:")
        traceback.print_exc()

if __name__ == "__main__":
    main()