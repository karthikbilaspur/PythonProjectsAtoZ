import shutil
import sys
from pathlib import Path

def main():
    args = sys.argv[1:]
    force = "--force" in args
    if force:
        args.remove("--force")
    if len(args)!= 2:
        print("Usage: python 04_safe_copy.py <src> <dst> [--force]")
        sys.exit(1)

    src, dst = Path(args[0]), Path(args[1])
    if dst.exists() and not force:
        print(f"Error: {dst} exists. Use --force to overwrite.")
        sys.exit(1)
    shutil.copy2(src, dst)
    print(f"Copied {src} -> {dst}")

if __name__ == "__main__":
    main()

