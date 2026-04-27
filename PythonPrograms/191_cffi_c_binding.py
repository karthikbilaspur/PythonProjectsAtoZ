"""
191_cffi_c_binding.py - Wrap C library with cffi, release the GIL

Builds a small C lib with a CPU-bound function, wraps it via cffi.
Calls the C function inside `with ffi.release_gil()` so Python threads
aren't blocked. Compares with vs without GIL release.
Run: pip install cffi
     python 191_cffi_c_binding.py
"""
import cffi
import time
import threading
import os

# --- 1. Define C source and CFFI interface ---
C_SOURCE = """
#include <stdint.h>
#include <math.h>

// CPU-bound: sum of sqrt(i) for i in [0, n). Takes ~1s for n=50M
double heavy_sum(uint64_t n) {
    double acc = 0.0;
    for (uint64_t i = 0; i < n; i++) {
        acc += sqrt((double)i);
    }
    return acc;
}
"""

CDEF = """
double heavy_sum(uint64_t n);
"""

# --- 2. Build C extension with cffi at import time ---
ffi = cffi.FFI()
ffi.cdef(CDEF)
ffi.set_source("_heavy_cffi", C_SOURCE) # module name

# Compile if not already built. Creates _heavy_cffi.so
if not os.path.exists(ffi.compile(tmpdir=".")):
    pass # compile() returns path, builds if needed

# Import the compiled module
from _heavy_cffi import lib, ffi as _ffi # lib.heavy_sum available

# --- 3. Python wrappers: with vs without GIL release ---
def call_with_gil(n: int) -> float:
    """Call C func while holding GIL. Blocks other Python threads."""
    return lib.heavy_sum(n) # GIL held during entire C call

def call_without_gil(n: int) -> float:
    """Release GIL during C call. Other Python threads can run."""
    with _ffi.release_gil(): # GIL released here
        result = lib.heavy_sum(n)
    return result

# --- 4. Demo: show GIL impact with threads ---
def worker(name: str, delay: float):
    """Simple Python thread that prints every 0.2s to show if blocked."""
    t0 = time.time()
    while time.time() - t0 < delay:
        print(f"[{name}] tick {time.time()-t0:.1f}s")
        time.sleep(0.2)

def benchmark():
    N = 50_000_000 # ~1s of C CPU time

    print("=== 1. Call WITH GIL held ===")
    t = threading.Thread(target=worker, args=("bg", 1.5), daemon=True)
    t.start()
    t0 = time.time()
    res = call_with_gil(N)
    dt = time.time() - t0
    print(f"Result: {res:.2f}, time: {dt:.2f}s")
    t.join()
    # Note: 'bg' thread prints freeze while C runs because GIL is held

    print("\n=== 2. Call WITHOUT GIL ===")
    t = threading.Thread(target=worker, args=("bg", 1.5), daemon=True)
    t.start()
    t0 = time.time()
    res = call_without_gil(N)
    dt = time.time() - t0
    print(f"Result: {res:.2f}, time: {dt:.2f}s")
    t.join()
    # Note: 'bg' thread keeps printing while C runs because GIL released

def benchmark_threadpool():
    """Show real speedup: run 4 C calls in parallel."""
    import concurrent.futures
    N = 30_000_000

    def run_batch(release_gil: bool):
        fn = call_without_gil if release_gil else call_with_gil
        t0 = time.time()
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            futs = [ex.submit(fn, N) for _ in range(4)]
            results = [f.result() for f in futs]
        return time.time() - t0, results

    print("\n=== 3. ThreadPool: 4x calls WITH GIL ===")
    dt, _ = run_batch(False)
    print(f"Time: {dt:.2f}s # ~4x serial time, no parallelism")

    print("\n=== 4. ThreadPool: 4x calls WITHOUT GIL ===")
    dt, _ = run_batch(True)
    print(f"Time: {dt:.2f}s # ~1x serial time, true parallelism")

if __name__ == "__main__":
    benchmark()
    benchmark_threadpool()