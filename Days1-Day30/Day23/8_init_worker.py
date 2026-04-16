import sys
import os
import multiprocessing as mp

def init_worker(val):
    global HEAVY
    HEAVY = val * val
    print(f"[{os.getpid()}] Initialized HEAVY={HEAVY}")

def use_global(x):
    return x + HEAVY

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    init_arg = 10

    with mp.Pool(n, initializer=init_worker, initargs=(init_arg,)) as pool:
        results = pool.map(use_global, range(n))
    print(f"Results: {results}")