"""
194_zero_copy_ipc.py - Zero-Copy IPC with multiprocessing.shared_memory

Creates a shared memory block, maps it as NumPy array in parent + child.
Child writes data, parent reads it. No serialization, no copies.
Uses multiprocessing.Event for sync. Linux/macOS/Windows 3.8+.
Run: python 194_zero_copy_ipc.py
"""
import time
import numpy as np
from multiprocessing import Process, Event
from multiprocessing import shared_memory
import os

SHM_NAME = "zero_copy_demo"
N = 50_000_000 # 50M float64 = 400MB
DTYPE = np.float64

def child_process(ready: Event, done: Event, shm_name: str, n: int):
    """Child: attach to existing shm, write data, signal done."""
    # 1. Attach to existing shared memory by name
    shm = shared_memory.SharedMemory(name=shm_name)
    # 2. Create NumPy array view over shm buffer. Zero copy.
    arr = np.ndarray((n,), dtype=DTYPE, buffer=shm.buf)

    print(f"[Child {os.getpid()}] Attached to shm {shm_name}, size={shm.size/1e6:.1f}MB")

    # 3. Wait for parent to say memory is ready
    ready.wait()

    # 4. Write directly into shared memory. No copy, no pickle.
    t0 = time.time()
    arr[:] = np.arange(n, dtype=DTYPE) # vectorized fill
    arr *= 2.5 # in-place op, still zero copy
    dt = time.time() - t0
    print(f"[Child {os.getpid()}] Wrote {n:,} elements in {dt:.3f}s")

    # 5. Signal parent, then close local handle. OS keeps shm alive.
    done.set()
    shm.close() # child detaches, but memory lives until unlink

def parent_process():
    """Parent: create shm, spawn child, read result zero-copy."""
    # 1. Create shared memory block. OS-backed, not Python heap.
    size_bytes = N * np.dtype(DTYPE).itemsize
    try:
        shm = shared_memory.SharedMemory(name=SHM_NAME, create=True, size=size_bytes)
    except FileExistsError:
        # Cleanup if crashed last run
        shm = shared_memory.SharedMemory(name=SHM_NAME)
        shm.close(); shm.unlink()
        shm = shared_memory.SharedMemory(name=SHM_NAME, create=True, size=size_bytes)

    # 2. NumPy view over same buffer. Zero copy.
    arr = np.ndarray((N,), dtype=DTYPE, buffer=shm.buf)
    arr.fill(0) # init so we can detect child writes
    print(f"[Parent {os.getpid()}] Created shm {SHM_NAME}, {size_bytes/1e6:.1f}MB")

    # 3. Sync events: ready=parent done init, done=child done write
    ready, done = Event(), Event()

    # 4. Spawn child. It will attach by name.
    p = Process(target=child_process, args=(ready, done, SHM_NAME, N))
    p.start()

    # 5. Tell child we’re ready, then wait for it to finish
    ready.set()
    print("[Parent] Waiting for child...")
    done.wait()

    # 6. Read result. Data is already here, no IPC transfer.
    t0 = time.time()
    checksum = arr.sum() # read 400MB from shared memory
    first_last = arr[0], arr[-1]
    dt = time.time() - t0
    print(f"[Parent] Read checksum={checksum:.1f} in {dt:.3f}s")
    print(f"[Parent] First/last: {first_last}")
    # Expected: first=0*2.5=0, last=(N-1)*2.5

    # 7. Cleanup: unlink destroys shm after last close()
    p.join()
    shm.close()
    shm.unlink()
    print("[Parent] Shared memory unlinked, done.")

def benchmark_vs_pickle():
    """Compare zero-copy vs Queue which pickles."""
    from multiprocessing import Queue
    import pickle

    a = np.arange(N // 10, dtype=DTYPE) # smaller for pickle test

    t0 = time.time()
    q = Queue()
    q.put(a) # pickle + copy ~40MB
    b = q.get() # unpickle + copy
    dt_pickle = time.time() - t0

    t0 = time.time()
    shm = shared_memory.SharedMemory(create=True, size=a.nbytes)
    arr = np.ndarray(a.shape, dtype=a.dtype, buffer=shm.buf)
    arr[:] = a # zero-copy write
    b = arr[:] # zero-copy read: view, but data already mapped
    dt_shm = time.time() - t0
    shm.close(); shm.unlink()

    print(f"\nBenchmark {a.nbytes/1e6:.1f}MB:")
    print(f"Queue pickle: {dt_pickle:.3f}s")
    print(f"SharedMemory: {dt_shm:.3f}s speedup={dt_pickle/dt_shm:.1f}x")

if __name__ == "__main__":
    parent_process()
    benchmark_vs_pickle()