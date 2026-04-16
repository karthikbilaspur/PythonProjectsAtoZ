# What it does: Print OS, Python version, CPU count with platform + sys.

#!/usr/bin/env python3
import platform
import sys
import os

def main():
    print(f"System: {platform.system()} {platform.release()}")
    print(f"Machine: {platform.machine()}")
    print(f"Python: {sys.version.split()[0]}")
    print(f"Executable: {sys.executable}")
    print(f"CPU count: {os.cpu_count()}")
    print(f"Platform: {sys.platform}")

if __name__ == "__main__":
    main()