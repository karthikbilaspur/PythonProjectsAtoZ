#!/usr/bin/env python3
"""Context manager that logs entry/exit and exceptions."""
from __future__ import annotations

import argparse
import logging
import sys
from contextlib import contextmanager
from typing import Iterator

@contextmanager
def logblock(name: str) -> Iterator[None]:
    """Log block entry, exit, and any exception."""
    logging.info(f"Enter {name}")
    try:
        yield
        logging.info(f"Exit {name} OK")
    except Exception as e:
        logging.exception(f"Exit {name} with error: {e}")
        raise

def main() -> None:
    parser = argparse.ArgumentParser(description="Demo logging context")
    parser.add_argument("--name", default="task", help="Block name")
    parser.add_argument("--fail", action="store_true", help="Raise error inside")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        with logblock(args.name):
            if args.fail:
                raise ValueError("boom")
            print("Work done")
    except ValueError:
        sys.exit(1)

if __name__ == "__main__":
    main()