"""
192_simd_numpy.py - Use Numba/SIMD intrinsics to vectorize computations

Compares 4 versions of `sum(a[i] * b[i] + c)`:
1. Pure Python loop
2. NumPy vectorized
3. Numba @njit loop
4. Numba @vectorize with explicit SIMD + fastmath
Run: pip install numba numpy
     python 192_simd_numpy.py
"""
import time
import numpy as np
from numba import njit, vectorize, prange, float64

# --- 1. Pure Python: baseline, slow ---
def py_dot_add(a, b, c):
    """sum(a[i] * b[i] + c) with Python loop."""
    total = 0.0
    for i in range(len(a)):
        total += a[i] * b[i] + c
    return total

# --- 2. NumPy: vectorized in C, uses SIMD if compiled with it ---
def np_dot_add(a, b, c):
    """NumPy: a.dot(b) + c*len(a). Auto-SIMD via BLAS/AVX."""
    return np.sum(a * b + c) # or np.dot(a, b) + c * len(a)

# --- 3. Numba @njit: JIT compile loop, LLVM auto-vectorizes ---
@njit(fastmath=True) # fastmath enables reassociation, helps SIMD
def nb_dot_add(a, b, c):
    """Numba JIT. LLVM will auto-vectorize this loop to AVX/SSE."""
    total = 0.0
    for i in range(a.size):
        total += a[i] * b[i] + c
    return total

# --- 4. Numba @njit parallel: explicit loop parallelism + SIMD ---
@njit(parallel=True, fastmath=True)
def nb_dot_add_parallel(a, b, c):
    """Numba parallel. Splits loop across cores + SIMD per core."""
    total = 0.0
    # prange tells Numba this loop is parallelizable
    for i in prange(a.size):
        total += a[i] * b[i] + c
    return total

# --- 5. Numba @vectorize: explicit SIMD ufunc ---
# `target='parallel'` uses multiple threads. `fastmath=True` enables FMA.
@vectorize([float64(float64, float64, float64)], target='parallel', fastmath=True)
def nb_vec_mul_add(a_i, b_i, c):
    """Compiles to SIMD ufunc: processes 4-8 doubles per instruction."""
    return a_i * b_i + c # LLVM emits vfmadd231pd or vfma on AVX2/FMA

def nb_vec_dot_add(a, b, c):
    """Use vectorized ufunc, then sum. SIMD + multi-core."""
    return np.sum(nb_vec_mul_add(a, b, c))

# --- Benchmark helpers ---
def timeit(fn, *args, repeat=3):
    """Run fn, return best time. Warmup first."""
    fn(*args) # warmup for JIT
    best = float('inf')
    for _ in range(repeat):
        t0 = time.time()
        res = fn(*args)
        best = min(best, time.time() - t0)
    return res, best

def benchmark():
    N = 20_000_000
    a = np.random.rand(N).astype(np.float64)
    b = np.random.rand(N).astype(np.float64)
    c = 1.2345

    print(f"N = {N:,}, dtype=float64")
    print("-" * 50)

    res, t = timeit(py_dot_add, a, b, c, repeat=1)
    print(f"1. Python loop: {t:.4f}s res={res:.2f}")

    res, t = timeit(np_dot_add, a, b, c)
    print(f"2. NumPy vectorized: {t:.4f}s res={res:.2f} speedup={t_py/t:.1f}x")

    res, t = timeit(nb_dot_add, a, b, c)
    print(f"3. Numba @njit: {t:.4f}s res={res:.2f} speedup={t_py/t:.1f}x")

    res, t = timeit(nb_dot_add_parallel, a, b, c)
    print(f"4. Numba parallel: {t:.4f}s res={res:.2f} speedup={t_py/t:.1f}x")

    res, t = timeit(nb_vec_dot_add, a, b, c)
    print(f"5. Numba @vectorize: {t:.4f}s res={res:.2f} speedup={t_py/t:.1f}x")

    print("\nTip: Run `NUMBA_DUMP_ASSEMBLY=1 python 192_simd_numpy.py`")
    print(" to see AVX/FMA instructions like vfmadd231pd.")

if __name__ == "__main__":
    # Cache t_py for speedup calc
    a = np.random.rand(1000); b = np.random.rand(1000); c = 1.0
    _, t_py = timeit(py_dot_add, a, b, c, repeat=1)
    benchmark()