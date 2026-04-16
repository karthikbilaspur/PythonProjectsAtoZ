# What it does: Print script runtime using time.perf_counter().

#!/usr/bin/env python3
import time

def main():
    start = time.perf_counter()
    input("Press Enter to stop timer...")
    elapsed = time.perf_counter() - start
    print(f"Elapsed: {elapsed:.3f} seconds")

if __name__ == "__main__":
    main()