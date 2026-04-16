import sys
import os
import time
import multiprocessing as mp

def worker(name, delay):
    print(f"[{os.getpid()}] {name} starting")
    time.sleep(delay)
    print(f"[{os.getpid()}] {name} done")

if __name__ == "__main__":
    names = sys.argv[1:] if len(sys.argv) > 1 else ["worker1", "worker2"]
    delay = 1.0
    procs = []

    start = time.perf_counter()
    for name in names:
        p = mp.Process(target=worker, args=(name, delay))
        p.start()
        procs.append(p)

    for p in procs:
        p.join()

    elapsed = time.perf_counter() - start
    print(f"All done in {elapsed:.2f}s with {len(procs)} processes")