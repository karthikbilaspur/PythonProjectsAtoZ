#!/usr/bin/env python3
"""
Day 29: C-Extensions & Performance — Enhanced Edition

Focus: When Python is too slow. Full toolbox: NumPy, Cython, cffi, ctypes, numba,
nogil threads, multiprocessing shared memory, and profiling.

Run: python Day29.py
For full demo: pip install cython numpy numba cffi
If deps missing, it skips gracefully and tells you what you’re missing.

What’s new vs v1:
1. cffi: call C with less pain than ctypes, ABI or API mode
2. numba: JIT compile Python loops with @jit, no C code
3. nogil + threads: prove it actually runs in parallel
4. multiprocessing + shared_memory: bypass GIL for CPU work
5. Build system notes: how this maps to pyproject.toml in real projects
6. Failure modes: what breaks boundscheck, GIL, refcounts
"""
from __future__ import annotations
import ctypes
import math
import multiprocessing as mp
import os
import sys
import tempfile
import textwrap
import threading
import time
import timeit
from array import array
from multiprocessing import shared_memory
from typing import Sequence

print("=== Day 29: C-Extensions & Performance — Enhanced ===")

N = 10_000_000 # 10M. Bump to 100M if you want to suffer.
DATA = array('d', range(N)) # C double array, not Python objects

# ---------------------------------------------------------------------------
# 0. BASELINE: Pure Python
# ---------------------------------------------------------------------------
def sum_squares_py(data: Sequence[float]) -> float:
    """Baseline. CPython bytecode + GIL + PyObject overhead."""
    total = 0.0
    for x in data:
        total += x * x
    return total

# ---------------------------------------------------------------------------
# 1. NUMPY: The 80% solution. Vectorized C loops.
# ---------------------------------------------------------------------------
try:
    import numpy as np
    HAS_NUMPY = True
    def sum_squares_numpy(data: np.ndarray) -> float:
        # np.dot uses BLAS. Fastest single-core option for this problem.
        return float(np.dot(data, data))
except ImportError:
    HAS_NUMPY = False
    np = None

# ---------------------------------------------------------------------------
# 2. CTYPES: Call existing C libs. Stdlib. No compile step.
# Good for: libc, system libs. Bad for: per-element callbacks.
# ---------------------------------------------------------------------------
def ctypes_demo() -> None:
    """Show pointer access + struct. Don’t use for hot loops."""
    # Example: call libc pow(double, double)
    libc = ctypes.CDLL(ctypes.util.find_library("m") or "libm.so.6")
    libc.pow.restype = ctypes.c_double
    libc.pow.argtypes = [ctypes.c_double, ctypes.c_double]
    print(f"ctypes pow(2,10) = {libc.pow(2.0, 10.0)}")

    # Pass array to C: get raw pointer
    addr, length = DATA.buffer_info()
    ptr = ctypes.cast(addr, ctypes.POINTER(ctypes.c_double))
    # ptr[0] now accesses DATA[0] with no copy. Useful for C APIs.
    print(f"ctypes first elem via pointer: {ptr[0]}")

# ---------------------------------------------------------------------------
# 3. CFFI: Better ctypes. API mode can call headers, ABI mode like ctypes.
# ---------------------------------------------------------------------------
def cffi_demo() -> None:
    try:
        from cffi import FFI
    except ImportError:
        print("cffi not installed. pip install cffi")
        return
    ffi = FFI()
    ffi.cdef("double sqrt(double x);")
    C = ffi.dlopen(ctypes.util.find_library("m"))
    print(f"cffi sqrt(2) = {C.sqrt(2.0)}")
    # cffi ABI mode: like ctypes but faster calls
    # cffi API mode: compile C code at runtime, even faster, needs compiler

# ---------------------------------------------------------------------------
# 4. NUMBA: JIT for numeric Python. Add @jit and get C speed.
# ---------------------------------------------------------------------------
def numba_demo():
    try:
        from numba import jit, prange
    except ImportError:
        print("numba not installed. pip install numba")
        return None

    @jit(nopython=True, parallel=True) # nopython=True = no Python fallback
    def sum_squares_numba(data):
        total = 0.0
        # prange = parallel range. Uses threads + nogil automatically.
        for i in prange(data.size):
            total += data[i] * data[i]
        return total

    return sum_squares_numba

# ---------------------------------------------------------------------------
# 5. CYTHON: Write Python, add types, compile. Best control.
# We compile inline with pyximport so this stays one file.
# ---------------------------------------------------------------------------
CYTHON_CODE = """
# cython: language_level=3, boundscheck=False, wraparound=False, cdivision=True
# cdivision=True: no Python ZeroDivisionError check. Faster mod/div.
import cython
from cython.parallel import prange

@cython.boundscheck(False)
@cython.wraparound(False)
def sum_squares_cy(double[::1] data):
    cdef double total = 0.0
    cdef Py_ssize_t i, n = data.shape[0]
    for i in range(n):
        total += data[i] * data[i]
    return total

@cython.boundscheck(False)
@cython.wraparound(False)
def sum_squares_cy_nogil(double[::1] data):
    cdef double total = 0.0
    cdef Py_ssize_t i, n = data.shape[0]
    with nogil: # GIL released. No Python objects allowed here.
        for i in range(n):
            total += data[i] * data[i]
    return total

@cython.boundscheck(False)
@cython.wraparound(False)
def sum_squares_cy_threads(double[::1] data, int num_threads):
    cdef double total = 0.0
    cdef Py_ssize_t i, n = data.shape[0]
    # prange = OpenMP parallel for. Real threads, no GIL.
    for i in prange(n, nogil=True, num_threads=num_threads):
        total += data[i] * data[i]
    return total
"""

def compile_cython():
    try:
        import pyximport
        import numpy as np
    except ImportError:
        print("Cython demo skipped. pip install cython numpy")
        return None
    pyximport.install(setup_args={"include_dirs": np.get_include()}, language_level=3)
    with tempfile.NamedTemporaryFile(mode="w", suffix=".pyx", delete=False) as f:
        f.write(CYTHON_CODE)
        mod_path = f.name
    mod_name = os.path.splitext(os.path.basename(mod_path))[0]
    sys.path.insert(0, os.path.dirname(mod_path))
    try:
        return __import__(mod_name)
    finally:
        sys.path.pop(0)

# ---------------------------------------------------------------------------
# 6. MULTIPROCESSING + SHARED MEMORY: Bypass GIL with processes.
# New in 3.8. Zero-copy between processes.
# ---------------------------------------------------------------------------
def sum_squares_mp_chunk(shm_name: str, shape: tuple, dtype: str, start: int, end: int) -> float:
    """Worker for Pool. Attaches to existing shared memory."""
    shm = shared_memory.SharedMemory(name=shm_name)
    arr = np.ndarray(shape, dtype=dtype, buffer=shm.buf) # no copy
    total = float(np.sum(arr[start:end] * arr[start:end]))
    shm.close() # don’t unlink, main process owns it
    return total

def sum_squares_multiprocess(data: np.ndarray, workers: int = os.cpu_count() or 2) -> float:
    shm = shared_memory.SharedMemory(create=True, size=data.nbytes)
    shm_arr = np.ndarray(data.shape, dtype=data.dtype, buffer=shm.buf)
    shm_arr[:] = data[:] # copy once into shared memory
    chunk = len(data) // workers
    args = [(shm.name, data.shape, str(data.dtype), i*chunk,
             len(data) if i == workers-1 else (i+1)*chunk) for i in range(workers)]
    with mp.Pool(workers) as pool:
        results = pool.starmap(sum_squares_mp_chunk, args)
    shm.close()
    shm.unlink() # free shared memory
    return sum(results)

# ---------------------------------------------------------------------------
# 7. THREADING + NOGIL: Prove Cython nogil actually parallelizes
# ---------------------------------------------------------------------------
def threading_nogil_demo(cy_mod, arr: np.ndarray):
    """Run CPU loop in thread while Cython nogil runs. If GIL held, thread stalls."""
    if not cy_mod:
        return
    result = {}
    def python_spin():
        t0 = time.time()
        _ = sum(range(5_000_000)) # pure Python CPU work
        result["python"] = time.time() - t0

    t = threading.Thread(target=python_spin)
    t0 = time.time()
    t.start()
    cy_result = cy_mod.sum_squares_cy_nogil(arr) # releases GIL
    t.join()
    t1 = time.time()
    print(f"Threading demo: Cython nogil took {t1-t0:.3f}s, Python thread took {result['python']:.3f}s")
    print("If times overlap, nogil worked. If Python thread waited, GIL was held.")

# ---------------------------------------------------------------------------
# 8. BENCHMARK ALL
# ---------------------------------------------------------------------------
def bench():
    print(f"\nBenchmarking N={N:,}")
    res = {}

    t = timeit.timeit(lambda: sum_squares_py(DATA), number=1)
    res["Python"] = t
    print(f"Python: {t:.4f}s")

    if HAS_NUMPY:
        arr = np.frombuffer(DATA, dtype=np.float64)
        t = timeit.timeit(lambda: sum_squares_numpy(arr), number=5) / 5
        res["NumPy"] = t
        print(f"NumPy: {t:.4f}s Speedup: {res['Python']/t:.1f}x")

        numba_fn = numba_demo()
        if numba_fn:
            numba_fn(arr) # compile
            t = timeit.timeit(lambda: numba_fn(arr), number=5) / 5
            res["Numba"] = t
            print(f"Numba JIT: {t:.4f}s Speedup: {res['Python']/t:.1f}x")

        cy = compile_cython()
        if cy:
            t = timeit.timeit(lambda: cy.sum_squares_cy(arr), number=5) / 5
            res["Cython"] = t
            print(f"Cython: {t:.4f}s Speedup: {res['Python']/t:.1f}x")

            t = timeit.timeit(lambda: cy.sum_squares_cy_nogil(arr), number=5) / 5
            res["Cython nogil"] = t
            print(f"Cython nogil: {t:.4f}s Speedup: {res['Python']/t:.1f}x")

            t = timeit.timeit(lambda: cy.sum_squares_cy_threads(arr, os.cpu_count() or 2), number=5) / 5
            res["Cython threads"] = t
            print(f"Cython prange: {t:.4f}s Speedup: {res['Python']/t:.1f}x")

            threading_nogil_demo(cy, arr)

        # Multiprocessing only worth it for huge N due to IPC overhead
        if N >= 5_000_000:
            t = timeit.timeit(lambda: sum_squares_multiprocess(arr), number=2) / 2
            res["MP sharedmem"] = t
            print(f"MP shared_mem: {t:.4f}s Speedup: {res['Python']/t:.1f}x")

    ctypes_demo()
    cffi_demo()

# ---------------------------------------------------------------------------
# 9. BUILD SYSTEM NOTES: How to do this in real projects
# ---------------------------------------------------------------------------
def build_notes():
    print(textwrap.dedent("""
    \nHow to ship this in real life:

    1. pyproject.toml with setuptools + Cython:
       [build-system]
       requires = ["setuptools", "cython", "numpy"]
       build-backend = "setuptools.build_meta"

       [tool.setuptools.ext_modules]
       sum_cy = {source = "src/sum_cy.pyx"}

    2. Then `pip install -e.` compiles on install.

    3. For numba: just pip install numba. No build step. Ships as pure Python.

    4. For cffi API mode: write _builder.py that calls ffi.compile()

    5. Distribute wheels: `cibuildwheel` builds for all OS. Users get no compile.

    Rule: If `pip install` needs a C compiler on user machine, you did it wrong.
    """))

def main():
    bench()
    build_notes()
    print("\nDecision tree:")
    print("1. Can NumPy do it? Use NumPy. Done.")
    print("2. Custom loop, <100 lines? Use Numba @jit. Done.")
    print("3. Need classes, exceptions, C API? Use Cython.")
    print("4. Calling existing.so? Use cffi ABI mode.")
    print("5. Need real threads? Cython nogil or Numba parallel.")
    print("6. Need multi-core + lots of RAM? multiprocessing + shared_memory.")
    print("7. Still slow? Rewrite hot 20 lines in Rust + PyO3 + maturin.")

if __name__ == "__main__":
    mp.set_start_method("spawn", force=True) # needed for MP on macOS
    main()