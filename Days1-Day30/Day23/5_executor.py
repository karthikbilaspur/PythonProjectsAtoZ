import sys
import os
from concurrent.futures import ProcessPoolExecutor

def heavy_task(line):
    n = int(line.strip())
    return n, sum(i * i for i in range(n))

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else None
    if path:
        with open(path) as f:
            lines = f.readlines()
    else:
        print("Enter numbers, Ctrl+D to end:")
        lines = sys.stdin.readlines()

    with ProcessPoolExecutor(max_workers=os.cpu_count()) as ex:
        futures = [ex.submit(heavy_task, line) for line in lines if line.strip()]
        for fut in futures:
            n, result = fut.result()
            print(f"n={n} -> sum_squares={result}")