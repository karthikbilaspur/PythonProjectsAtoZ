#!/usr/bin/env python3
"""
Run commands with subprocess.run: timeout, check, capture.

Part of Day 23: Subprocess & Platform
"""
from __future__ import annotations

import argparse
import subprocess
import sys

def main() -> None:
    parser = argparse.ArgumentParser(description="Run command with options")
    parser.add_argument("cmd", help="Command to run")
    parser.add_argument("--timeout", type=float, help="Kill after N seconds")
    parser.add_argument("--check", action="store_true", help="Exit 1 on non-zero code")
    parser.add_argument("--quiet", action="store_true", help="Don't print stdout")
    args = parser.parse_args()

    try:
        res = subprocess.run(
            args.cmd,
            shell=True,
            text=True,
            capture_output=True,
            timeout=args.timeout,
            check=args.check,
        )
        if not args.quiet:
            if res.stdout:
                print(res.stdout, end="")
            if res.stderr:
                print(res.stderr, end="", file=sys.stderr)
        sys.exit(res.returncode)
    except subprocess.TimeoutExpired:
        print(f"Error: timeout after {args.timeout}s", file=sys.stderr)
        sys.exit(1)
    except subprocess.CalledProcessError as e:
        print(f"Error: command failed with code {e.returncode}", file=sys.stderr)
        if e.stderr:
            print(e.stderr, end="", file=sys.stderr)
        sys.exit(e.returncode)

if __name__ == "__main__":
    main()