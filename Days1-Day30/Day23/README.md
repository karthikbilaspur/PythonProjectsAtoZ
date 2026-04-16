# Day 23: Multiprocessing & Parallel CPU

**Focus**: True parallelism for CPU-bound work. Bypassing the GIL with processes. Inter-process communication.

Day 22 covered `asyncio` for I/O concurrency. Day 23 covers `multiprocessing` for CPU parallelism. The GIL means threads don't help with pure Python CPU work. Processes do.

## Core Modules

| Module | Use Case |
| --- | --- |
| `multiprocessing` | Process, Pool, Queue, Lock, Value, Array |
| `concurrent.futures` | ProcessPoolExecutor, as_completed |
| `os` | cpu_count, getpid |

## Programs

| File | Concept | Example |
| --- | --- | --- |
| 01_pool_map.py | Pool.map for CPU work | `python 01_pool_map.py 8` |
| 02_process.py | Manual Process + join | `python 02_process.py worker1 worker2` |
| 03_queue_ipc.py | mp.Queue producer/consumer | `python 03_queue_ipc.py 4` |
| 04_lock.py | mp.Lock to sync stdout | `python 04_lock.py 6` |
| 05_executor.py | ProcessPoolExecutor + submit | `python 05_executor.py tasks.txt` |
| 06_as_completed.py | futures.as_completed | `python 06_as_completed.py 8` |
| 07_shared_value.py | Value/Array shared memory | `python 07_shared_value.py 1000000` |
| 08_init_worker.py | Pool initializer + initargs | `python 08_init_worker.py 4` |
| 09_cpu_vs_async.py | Benchmark: mp vs asyncio | `python 09_cpu_vs_async.py 20000000` |
| 10_chunksize.py | Pool.map chunksize tuning | `python 10_chunksize.py 100 --chunk 5` |

## Running Everything

Run individual files using the examples above, or run all of them:
