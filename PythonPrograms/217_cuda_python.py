import cupy as cp
import numpy as np
import time

# Write CUDA C++ kernel as a string. CuPy JIT-compiles it with NVRTC at runtime.
cuda_source = r'''
extern "C" __global__
void vector_add_fused(const float* a, const float* b, float* out, float alpha, int n) {
    // Grid-stride loop so it works for any n and scales to multiple blocks
    int idx = blockDim.x * blockIdx.x + threadIdx.x;
    int stride = blockDim.x * gridDim.x;
    for (int i = idx; i < n; i += stride) {
        // Fused op: out = sin(a) * b + alpha. This is 1 kernel vs 3 in Python.
        out[i] = sinf(a[i]) * b[i] + alpha;
    }
}

extern "C" __global__
void matmul_tiled(const float* A, const float* B, float* C, int M, int N, int K) {
    // Naive tiled matmul C = A @ B. A:[M,K], B:[K,N], C:[M,N]
    __shared__ float Asub[16][16];
    __shared__ float Bsub[16][16];

    int bx = blockIdx.x; int by = blockIdx.y;
    int tx = threadIdx.x; int ty = threadIdx.y;

    int row = by * 16 + ty;
    int col = bx * 16 + tx;
    float sum = 0.0f;

    for (int t = 0; t < (K + 15) / 16; ++t) {
        if (row < M && t*16 + tx < K)
            Asub[ty][tx] = A[row*K + t*16 + tx];
        else
            Asub[ty][tx] = 0.0f;

        if (col < N && t*16 + ty < K)
            Bsub[ty][tx] = B[(t*16 + ty)*N + col];
        else
            Bsub[ty][tx] = 0.0f;

        __syncthreads();

        for (int k = 0; k < 16; ++k)
            sum += Asub[ty][k] * Bsub[k][tx];

        __syncthreads();
    }
    if (row < M && col < N)
        C[row*N + col] = sum;
}
'''

# Compile once. NVRTC caches the cubin.
module = cp.RawModule(code=cuda_source)
vector_add_kernel = module.get_function("vector_add_fused")
matmul_kernel = module.get_function("matmul_tiled")

def custom_vector_add(a: cp.ndarray, b: cp.ndarray, alpha: float) -> cp.ndarray:
    assert a.dtype == cp.float32 and b.dtype == cp.float32
    n = a.size
    out = cp.empty_like(a)

    # Launch config: 256 threads/block, enough blocks to cover n
    block = 256
    grid = (n + block - 1) // block

    # Args must be pointers/values matching C signature
    vector_add_kernel((grid,), (block,), (a, b, out, np.float32(alpha), np.int32(n)))
    return out

def custom_matmul(A: cp.ndarray, B: cp.ndarray) -> cp.ndarray:
    assert A.dtype == cp.float32 and B.dtype == cp.float32
    M, K = A.shape
    K2, N = B.shape
    assert K == K2
    C = cp.empty((M, N), dtype=cp.float32)

    block = (16, 16)
    grid = ((N + 15) // 16, (M + 15) // 16)
    matmul_kernel(grid, block, (A, B, C, np.int32(M), np.int32(N), np.int32(K)))
    return C

def benchmark():
    n = 50_000_000
    print(f"Vector add fused: n={n:,}")
    a_gpu = cp.random.rand(n, dtype=cp.float32)
    b_gpu = cp.random.rand(n, dtype=cp.float32)

    # CuPy native: 3 kernels + 2 temps
    cp.cuda.Stream.null.synchronize()
    start = time.time()
    out_cupy = cp.sin(a_gpu) * b_gpu + 0.5
    cp.cuda.Stream.null.synchronize()
    t_cupy = time.time() - start

    # Custom: 1 kernel, 0 temps
    cp.cuda.Stream.null.synchronize()
    start = time.time()
    out_custom = custom_vector_add(a_gpu, b_gpu, 0.5)
    cp.cuda.Stream.null.synchronize()
    t_custom = time.time() - start

    print(f"CuPy: {t_cupy*1e3:.2f} ms")
    print(f"Custom: {t_custom*1e3:.2f} ms speedup: {t_cupy/t_custom:.2f}x")
    print("Max diff:", float(cp.abs(out_cupy - out_custom).max()))

    print("\nMatmul 4096x4096:")
    M = N = K = 4096
    A = cp.random.rand(M, K, dtype=cp.float32)
    B = cp.random.rand(K, N, dtype=cp.float32)

    cp.cuda.Stream.null.synchronize()
    start = time.time()
    C_cupy = A @ B # cuBLAS
    cp.cuda.Stream.null.synchronize()
    t_cublas = time.time() - start

    cp.cuda.Stream.null.synchronize()
    start = time.time()
    C_custom = custom_matmul(A, B)
    cp.cuda.Stream.null.synchronize()
    t_custom_mm = time.time() - start

    print(f"cuBLAS: {t_cublas*1e3:.1f} ms")
    print(f"Custom: {t_custom_mm*1e3:.1f} ms ratio: {t_custom_mm/t_cublas:.1f}x slower")
    print("cuBLAS uses tensor cores. Custom shows how to write kernels.")

if __name__ == "__main__":
    print("CuPy version:", cp.__version__)
    print("CUDA device:", cp.cuda.Device().compute_capability)
    benchmark()