import triton
import triton.language as tl
import torch
import time

# Triton kernel: fused vector add + relu. C = relu(A * B + alpha)
@triton.jit
def fused_vec_kernel(
    a_ptr, b_ptr, c_ptr, alpha,
    n_elements,
    BLOCK_SIZE: tl.constexpr,
):
    # Programs are launched in a 1D grid. Each program handles BLOCK_SIZE elements.
    pid = tl.program_id(axis=0)
    block_start = pid * BLOCK_SIZE
    offsets = block_start + tl.arange(0, BLOCK_SIZE)
    mask = offsets < n_elements

    # Load A and B from DRAM to SRAM. mask avoids out-of-bounds.
    a = tl.load(a_ptr + offsets, mask=mask, other=0.0)
    b = tl.load(b_ptr + offsets, mask=mask, other=0.0)

    # Compute: fused multiply-add + relu, all in registers/SRAM
    c = a * b + alpha
    c = tl.maximum(c, 0.0) # relu

    # Write back to DRAM
    tl.store(c_ptr + offsets, c, mask=mask)

@triton.jit
def matmul_kernel(
    # Pointers to matrices
    a_ptr, b_ptr, c_ptr,
    # Matrix dimensions
    M, N, K,
    # Strides: how many elements to skip to get to next row/col
    stride_am, stride_ak,
    stride_bk, stride_bn,
    stride_cm, stride_cn,
    # Meta-parameters
    BLOCK_M: tl.constexpr, BLOCK_N: tl.constexpr, BLOCK_K: tl.constexpr,
    GROUP_M: tl.constexpr,
):
    """
    Tiled matmul C = A @ B. Triton version of the CUDA kernel.
    Each program computes a [BLOCK_M, BLOCK_N] tile of C.
    """
    pid = tl.program_id(axis=0)
    num_pid_m = tl.cdiv(M, BLOCK_M)
    num_pid_n = tl.cdiv(N, BLOCK_N)
    num_pid_in_group = GROUP_M * num_pid_n
    group_id = pid // num_pid_in_group
    first_pid_m = group_id * GROUP_M
    group_size_m = min(num_pid_m - first_pid_m, GROUP_M)
    pid_m = first_pid_m + (pid % group_size_m)
    pid_n = (pid % num_pid_in_group) // group_size_m

    # Pointers to the blocks
    offs_am = pid_m * BLOCK_M + tl.arange(0, BLOCK_M)
    offs_bn = pid_n * BLOCK_N + tl.arange(0, BLOCK_N)
    offs_k = tl.arange(0, BLOCK_K)
    a_ptrs = a_ptr + (offs_am[:, None] * stride_am + offs_k[None, :] * stride_ak)
    b_ptrs = b_ptr + (offs_k[:, None] * stride_bk + offs_bn[None, :] * stride_bn)

    # Accumulator in fp32 for precision
    acc = tl.zeros((BLOCK_M, BLOCK_N), dtype=tl.float32)
    for k in range(0, tl.cdiv(K, BLOCK_K)):
        # Mask for K dimension
        a = tl.load(a_ptrs, mask=offs_k[None, :] < K - k * BLOCK_K, other=0.0)
        b = tl.load(b_ptrs, mask=offs_k[:, None] < K - k * BLOCK_K, other=0.0)
        acc += tl.dot(a, b)
        a_ptrs += BLOCK_K * stride_ak
        b_ptrs += BLOCK_K * stride_bk

    c = acc.to(tl.float16) # or tl.float32

    offs_cm = pid_m * BLOCK_M + tl.arange(0, BLOCK_M)
    offs_cn = pid_n * BLOCK_N + tl.arange(0, BLOCK_N)
    c_ptrs = c_ptr + stride_cm * offs_cm[:, None] + stride_cn * offs_cn[None, :]
    c_mask = (offs_cm[:, None] < M) & (offs_cn[None, :] < N)
    tl.store(c_ptrs, c, mask=c_mask)

# Python wrappers: handle launching + block size autotuning
def fused_vec_add_relu(a: torch.Tensor, b: torch.Tensor, alpha: float) -> torch.Tensor:
    assert a.is_cuda and b.is_cuda and a.shape == b.shape
    n_elements = a.numel()
    c = torch.empty_like(a)

    # Grid function: returns tuple of grid dims
    grid = lambda meta: (triton.cdiv(n_elements, meta['BLOCK_SIZE']),)
    fused_vec_kernel[grid](
        a, b, c, alpha,
        n_elements,
        BLOCK_SIZE=1024, # autotune this with @triton.autotune
    )
    return c

@triton.autotune(
    configs=[
        triton.Config({'BLOCK_M': 128, 'BLOCK_N': 256, 'BLOCK_K': 64, 'GROUP_M': 8}, num_stages=3, num_warps=8),
        triton.Config({'BLOCK_M': 64, 'BLOCK_N': 256, 'BLOCK_K': 32, 'GROUP_M': 8}, num_stages=4, num_warps=4),
        triton.Config({'BLOCK_M': 128, 'BLOCK_N': 128, 'BLOCK_K': 32, 'GROUP_M': 8}, num_stages=4, num_warps=4),
    ],
    key=['M', 'N', 'K'],
)
def matmul(a, b):
    M, K = a.shape
    K, N = b.shape
    c = torch.empty((M, N), device=a.device, dtype=torch.float16)
    # 1D launch kernel where each block gets its own program.
    grid = lambda META: (triton.cdiv(M, META['BLOCK_M']) * triton.cdiv(N, META['BLOCK_N']),)
    matmul_kernel[grid](
        a, b, c,
        M, N, K,
        a.stride(0), a.stride(1),
        b.stride(0), b.stride(1),
        c.stride(0), c.stride(1),
    )
    return c

def benchmark():
    torch.manual_seed(0)
    n = 50_000_000
    a = torch.rand(n, device='cuda', dtype=torch.float32)
    b = torch.rand(n, device='cuda', dtype=torch.float32)

    # Warmup + autotune
    for _ in range(3):
        fused_vec_add_relu(a, b, 0.5)
    torch.cuda.synchronize()

    start = torch.cuda.Event(enable_timing=True)
    end = torch.cuda.Event(enable_timing=True)

    # PyTorch baseline: 3 kernels
    start.record()
    out_torch = torch.relu(a * b + 0.5)
    end.record()
    torch.cuda.synchronize()
    t_torch = start.elapsed_time(end)

    # Triton fused: 1 kernel
    start.record()
    out_triton = fused_vec_add_relu(a, b, 0.5)
    end.record()
    torch.cuda.synchronize()
    t_triton = start.elapsed_time(end)

    print(f"Vector fused n={n:,}")
    print(f"PyTorch: {t_torch:.2f} ms")
    print(f"Triton:  {t_triton:.2f} ms speedup: {t_torch/t_triton:.2f}x")
    print("Max diff:", (out_torch - out_triton).abs().max().item())

    # Matmul test
    M, N, K = 4096, 4096
    A = torch.rand((M, K), device='cuda', dtype=torch.float16)
    B = torch.rand((K, N), device='cuda', dtype=torch.float16)

    start.record()
    C_torch = A @ B # cuBLAS
    end.record()
    torch.cuda.synchronize()
    t_cublas = start.elapsed_time(end)

    start.record()
    C_triton = matmul(A, B)
    end.record()
    torch.cuda.synchronize()
    t_triton_mm = start.elapsed_time(end)

    print(f"\nMatmul {M}x{N}x{K} fp16:")
    print(f"cuBLAS: {t_cublas:.2f} ms")
    print(f"Triton: {t_triton_mm:.2f} ms ratio: {t_triton_mm/t_cublas:.2f}x")
    print("Allclose:", torch.allclose(C_torch, C_triton, atol=1e-2, rtol=1e-2))

if __name__ == "__main__":
    print("Triton version:", triton.__version__)
    print("GPU:", torch.cuda.get_device_name(0))
    benchmark()