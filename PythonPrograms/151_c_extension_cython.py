"""
Single-file Cython demo: Speed up a hot loop
Run: python 151_c_extension_cython.py
Requires: pip install cython
"""
import time
import pyximport
import numpy as np

# Tell pyximport to compile Cython code on the fly
pyximport.install(language_level=3, setup_args={"include_dirs": np.get_include()})

# ==================== CYTHON CODE ====================
# pyximport lets us write Cython directly in the string below
cython_code = """
# cython: language_level=3, boundscheck=False, wraparound=False
import cython
import numpy as np
cimport numpy as cnp

# Pure Python loop - slow
def sum_squares_py(n: int) -> float:
    '''Regular Python: ~500ms for n=10M'''
    total = 0.0
    for i in range(n):
        total += i * i
    return total

# Cython loop with types - 10-50x faster
def sum_squares_cy(int n) -> double:
    '''Cython with C types: ~10ms for n=10M'''
    cdef double total = 0.0
    cdef int i
    for i in range(n):
        total += i * i
    return total

# Cython + NumPy array - for real workloads
def sum_squares_numpy_cy(cnp.ndarray[cnp.int64_t, ndim=1] arr) -> double:
    '''Cython looping over NumPy array: no Python overhead'''
    cdef double total = 0.0
    cdef Py_ssize_t i
    cdef Py_ssize_t n = arr.shape[0]
    for i in range(n):
        total += arr[i] * arr[i]
    return total

# Python version for comparison
def sum_squares_numpy_py(arr: np.ndarray) -> float:
    total = 0.0
    for x in arr: # Python loop over numpy = slow
        total += x * x
    return total

# Vectorized numpy - the real baseline
def sum_squares_numpy_vec(arr: np.ndarray) -> float:
    return np.sum(arr * arr) # C loop inside numpy
"""

# Write the cython code to a temp module and import it
import tempfile, os, sys
with tempfile.NamedTemporaryFile(mode='w', suffix='.pyx', delete=False) as f:
    f.write(cython_code)
    cy_module_path = f.name

module_name = os.path.splitext(os.path.basename(cy_module_path))[0]
sys.path.insert(0, os.path.dirname(cy_module_path))
cy = __import__(module_name)

# ==================== BENCHMARK ====================
def benchmark(func, *args, name=""):
    start = time.perf_counter()
    result = func(*args)
    end = time.perf_counter()
    print(f"{name:<30} result={result:<15.1f} time={end-start:.4f}s")
    return end - start

def main():
    N = 10_000_000
    print(f"Benchmarking sum of squares for n={N:,}\n")

    # 1. Pure Python
    t_py = benchmark(cy.sum_squares_py, N, name="1. Pure Python")

    # 2. Cython typed
    t_cy = benchmark(cy.sum_squares_cy, N, name="2. Cython typed")
    print(f" Speedup vs Python: {t_py/t_cy:.1f}x\n")

    # 3. NumPy array tests
    arr = np.arange(N, dtype=np.int64)

    t_np_py = benchmark(cy.sum_squares_numpy_py, arr, name="3. Python loop over NumPy")
    t_np_cy = benchmark(cy.sum_squares_numpy_cy, arr, name="4. Cython loop over NumPy")
    print(f" Speedup vs Python loop: {t_np_py/t_np_cy:.1f}x")

    t_np_vec = benchmark(cy.sum_squares_numpy_vec, arr, name="5. NumPy vectorized")
    print(f" Cython vs NumPy vec: {t_np_cy/t_np_vec:.1f}x slower\n")

    print("Key takeaway: Cython beats Python loops by 20-50x.")
    print("NumPy vectorized is still king, but Cython wins when you can't vectorize.")

if __name__ == "__main__":
    main()