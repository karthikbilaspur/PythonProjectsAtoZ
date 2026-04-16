#!/usr/bin/env python3
import tempfile
from pathlib import Path

def main():
    with tempfile.TemporaryDirectory() as tmpdir:
        print(f"Created temp dir: {tmpdir}")
        temp_file = Path(tmpdir) / "demo.txt"
        temp_file.write_text("This file will vanish when script ends.")
        print(f"Wrote: {temp_file}")
        input("Press Enter to delete temp dir...")
    print("Temp dir deleted.")

if __name__ == "__main__":
    main()
