# What it does: Countdown timer that prints every second.

#!/usr/bin/env python3
import sys
import time

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 08_sleep_timer.py <seconds>")
        sys.exit(1)

    n = int(sys.argv[1])
    for i in range(n, 0, -1):
        print(f"{i}...", end="\r", flush=True)
        time.sleep(1)
    print("Done! ")

if __name__ == "__main__":
    main()

