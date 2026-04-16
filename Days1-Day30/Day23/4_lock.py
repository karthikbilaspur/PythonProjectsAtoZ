import sys
import multiprocessing as mp

def worker(lock, idx):
    with lock:
        print(f"Worker {idx} got the lock")
        for i in range(3):
            print(f" Worker {idx}: line {i}")

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    lock = mp.Lock()
    procs = [mp.Process(target=worker, args=(lock, i)) for i in range(n)]

    for p in procs:
        p.start()
    for p in procs:
        p.join()
    print("All workers finished cleanly")