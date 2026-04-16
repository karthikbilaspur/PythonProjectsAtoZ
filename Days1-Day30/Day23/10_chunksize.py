import sys
import time
import argparse
import multiprocessing as mp

def work(x):
    return sum(i for i in range(x % 1000))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("n", type=int, default=100)
    parser.add_argument("--chunk", type=int, default=None)
    args = parser.parse_args()

    data = list(range(args.n))

    start = time.perf_counter()
    with mp.Pool() as pool:
        results = pool.map(work, data, chunksize=args.chunk)
    elapsed = time.perf_counter() - start

    print(f"n={args.n}, chunksize={args.chunk}")
    print(f"Time: {elapsed:.3f}s, sum: {sum(results)}")