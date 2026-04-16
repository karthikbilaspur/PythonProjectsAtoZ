from pathlib import Path
import sys

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 06_disk_usage.py <folder>")
        sys.exit(1)

    folder = Path(sys.argv[1])
    for sub in folder.iterdir():
        if sub.is_dir():
            size = sum(f.stat().st_size for f in sub.rglob('*') if f.is_file())
            print(f"{sub.name}: {size / 1_048_576:.2f} MB")

if __name__ == "__main__":
    main()
