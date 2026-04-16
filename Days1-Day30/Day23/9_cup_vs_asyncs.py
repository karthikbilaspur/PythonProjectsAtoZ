import sys
import time
import asyncio
import multiprocessing as mp

def cpu_task(n):
    total = 0
    for i in range(n):
        total += i * i
    return total

async def async_cpu_task(n):
    return cpu_task(n)

def run_mp(n, workers):
    with mp.Pool(workers) as pool:
        return pool.map(cpu_task, [n] * workers)

async def run_async(n, tasks):
    coros = [async_cpu_task(n) for _ in range(tasks)]
    return await asyncio.gather(*coros)

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 50_000_000
    workers = mp.cpu_count()

    print(f"Running {workers} tasks of size {n}")

    start = time.perf_counter()
    run_mp(n, workers)
    mp_time = time.perf_counter() - start
    print(f"Multiprocessing: {mp_time:.2f}s")

    start = time.perf_counter()
    asyncio.run(run_async(n, workers))
    async_time = time.perf_counter() - start
    print(f"Asyncio: {async_time:.2f}s")

    print(f"Speedup: {async_time / mp_time:.1f}x using multiprocessing")