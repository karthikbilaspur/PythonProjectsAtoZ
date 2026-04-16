import sys
import time
import random
from concurrent.futures import ProcessPoolExecutor, as_completed

def work(item):
    delay = random.uniform(0.1, 1.0)
    time.sleep(delay)
    return item, item * item, delay

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    items = list(range(n))

    start = time.perf_counter()
    with ProcessPoolExecutor() as ex:
        futs = {ex.submit(work, x): x for x in items}
        for fut in as_completed(futs):
            x, res, delay = fut.result()
            print(f"Got {x}^2 = {res} after {delay:.2f}s")
    print(f"Total time: {time.perf_counter() - start:.2f}s")