#!/usr/bin/env python3
"""Auto-deleting temporary directory context manager."""
from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

def main() -> None:
    parser = argparse.ArgumentParser(description="Create temp dir that auto-deletes")
    parser.add_argument("--prefix", default="day21-", help="Temp dir prefix")
    args = parser.parse_args()

    with tempfile.TemporaryDirectory(prefix=args.prefix) as tmp:
        tmp_path = Path(tmp)
        print(f"Created: {tmp_path}")
        (tmp_path / "test.txt").write_text("hello")
        print(f"Contents: {list(tmp_path.iterdir())}")
    print("Directory auto-deleted on exit")

if __name__ == "__main__":
    main()