# cython: language_level=3, boundscheck=False, wraparound=False, cdivision=True
import numpy as np
cimport numpy as cnp
from cython.parallel import prange, threadid
from libc.math cimport sqrt, sin, cos
from libc.stdlib cimport malloc, free
from cython cimport nogil
import threading
import time

cnp.import_array()

# Example 1: Pure C function that releases GIL
cdef double heavy_compute(double x) nogil:
    """CPU-bound math. No Python objects, so we can run nogil."""
    cdef double res = 0.0
    cdef int i
    for i in range(10000):
        res += sin(x + i) * cos(x - i) + sqrt(x + i + 1.0)
    return res

# Example 2: Parallel array processing with prange
def parallel_map(double[:] arr):
    """
    Process a NumPy array in parallel using OpenMP prange.
    GIL is released inside the prange block.
    """
    cdef int n = arr.shape[0]
    cdef cnp.ndarray[cnp.float64_t, ndim=1] out = np.empty(n, dtype=np.float64)
    cdef double[:] out_view = out
    cdef int i, tid
    cdef double val

    # prange = parallel range. nogil is implicit.
    for i in prange(n, nogil=True, schedule='guided'):
        val = heavy_compute(arr[i])
        out_view[i] = val
        # tid = threadid() # can print to debug thread count
    return out

# Example 3: Manual thread pool with nogil blocks
cdef struct Job:
    double *input
    double *output
    int start
    int end

cdef void worker(Job *job) nogil:
    cdef int i
    for i in range(job.start, job.end):
        job.output[i] = heavy_compute(job.input[i])

def thread_pool_map(double[:] arr, int num_threads=8):
    """
    Manual C-level thread pool. We release GIL, spawn pthreads via OpenMP,
    then each thread runs pure C code. Python threads would block on GIL here.
    """
    cdef int n = arr.shape[0]
    cdef cnp.ndarray[cnp.float64_t, ndim=1] out = np.empty(n, dtype=np.float64)
    cdef double[:] out_view = out
    cdef int chunk = n // num_threads
    cdef int i, start, end
    cdef Job *jobs

    # Allocate job structs
    jobs = <Job*>malloc(num_threads * sizeof(Job))
    if not jobs:
        raise MemoryError()

    # Fill job structs
    for i in range(num_threads):
        start = i * chunk
        end = start + chunk if i < num_threads - 1 else n
        jobs[i].input = &arr[0]
        jobs[i].output = &out_view[0]
        jobs[i].start = start
        jobs[i].end = end

    # Run in parallel, GIL released
    with nogil:
        for i in prange(num_threads, schedule='static'):
            worker(&jobs[i])

    free(jobs)
    return out

# Example 4: Compare Python threads vs nogil threads
def py_thread_bench(double[:] arr, int threads=8):
    """Python threading: will NOT scale due to GIL."""
    cdef int n = arr.shape[0]
    cdef int chunk = n // threads
    out = np.empty(n, dtype=np.float64)

    def target(start, end):
        for i in range(start, end):
            out[i] = heavy_compute(arr[i]) # heavy_compute has nogil, but
            # Python loop + array indexing reacquires GIL constantly

    ts = []
    for i in range(threads):
        start = i * chunk
        end = start + chunk if i < threads - 1 else n
        t = threading.Thread(target=target, args=(start, end))
        t.start()
        ts.append(t)
    for t in ts:
        t.join()
    return out

# Benchmark helper
def run_bench():
    import time
    cdef int n = 200_000
    cdef int threads = 8
    arr = np.random.rand(n)

    print(f"Array size: {n}, Threads: {threads}")
    print(f"Note: heavy_compute does ~{10000 * n:,} math ops total")

    start = time.time()
    res1 = np.array([heavy_compute(x) for x in arr]) # Serial Python loop
    t_serial = time.time() - start
    print(f"Serial Python loop: {t_serial:.3f}s")

    start = time.time()
    res2 = py_thread_bench(arr, threads) # Python threads
    t_py_thread = time.time() - start
    print(f"Python threads: {t_py_thread:.3f}s speedup: {t_serial/t_py_thread:.2f}x")

    start = time.time()
    res3 = parallel_map(arr) # Cython prange nogil
    t_prange = time.time() - start
    print(f"Cython prange: {t_prange:.3f}s speedup: {t_serial/t_prange:.2f}x")

    start = time.time()
    res4 = thread_pool_map(arr, threads) # Manual nogil pool
    t_pool = time.time() - start
    print(f"Cython thread pool: {t_pool:.3f}s speedup: {t_serial/t_pool:.2f}x")

    assert np.allclose(res1, res3, rtol=1e-10)
    print("Results match.")