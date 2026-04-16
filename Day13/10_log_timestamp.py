# What it does: Generate ISO timestamps for log files.

#!/usr/bin/env python3
from datetime import datetime

def main():
    now = datetime.now().astimezone()
    iso = now.isoformat(timespec='seconds')
    safe = now.strftime("%Y%m%d_%H%M%S")
    print(f"ISO: {iso}")
    print(f"Filename safe: {safe}")

if __name__ == "__main__":
    main()

