import torch
import torch.nn as nn
import torch.nn.functional as F
import time
import triton
import triton.language as tl

device = "cuda" if torch.cuda.is_available() else "cpu"
torch.set_float32_matmul_precision('high')

# 1. BASIC: torch.compile fuses ops automatically
def unfused_layer_norm_gelu(x, weight, bias):
    """Memory bound: 3 reads + 3 writes"""
    mean = x.mean(dim=-1, keepdim=True)
    var = x.var(dim=-1, keepdim=True, unbiased=False)
    x = (x - mean) / torch.sqrt(var + 1e-5)
    x = x * weight + bias
    return F.gelu(x)

@torch.compile(fullgraph=True, mode="reduce-overhead")
def fused_layer_norm_gelu(x, weight, bias):
    """torch.compile + Triton backend fuses into 1 kernel: 1 read + 1 write"""
    mean = x.mean(dim=-1, keepdim=True)
    var = x.var(dim=-1, keepdim=True, unbiased=False)
    x = (x - mean) / torch.sqrt(var + 1e-5)
    x = x * weight + bias
    return F.gelu(x)

# 2. EXPLICIT: Write your own Triton kernel for max control
@triton.jit
def rmsnorm_gelu_kernel(
    X, Y, W, 
    stride_xm, stride_xn,
    stride_ym, stride_yn,
    N, eps,
    BLOCK_SIZE: tl.constexpr,
):
    row = tl.program_id(0)
    X += row * stride_xm
    Y += row * stride_ym
    
    # Compute variance
    _var = 0.0
    for off in range(0, N, BLOCK_SIZE):
        cols = off + tl.arange(0, BLOCK_SIZE)
        mask = cols < N
        x = tl.load(X + cols * stride_xn, mask=mask, other=0.0).to(tl.float32)
        _var += tl.sum(x * x, axis=0)
    var = _var / N
    rstd = 1 / tl.sqrt(var + eps)
    
    # Normalize + weight + GELU
    for off in range(0, N, BLOCK_SIZE):
        cols = off + tl.arange(0, BLOCK_SIZE)
        mask = cols < N
        x = tl.load(X + cols * stride_xn, mask=mask, other=0.0).to(tl.float32)
        w = tl.load(W + cols, mask=mask, other=1.0).to(tl.float32)
        x_hat = x * rstd * w
        
        # GELU: 0.5 * x * (1 + tanh(sqrt(2/pi) * (x + 0.044715 * x^3)))
        gelu = 0.5 * x_hat * (1 + tl.tanh(0.7978845608 * (x_hat + 0.044715 * x_hat * x_hat * x_hat)))
        tl.store(Y + cols * stride_yn, gelu, mask=mask)

def rmsnorm_gelu_triton(x, weight, eps=1e-6):
    assert x.is_cuda and weight.is_cuda
    M, N = x.shape
    y = torch.empty_like(x)
    BLOCK_SIZE = min(1024, triton.next_power_of_2(N))
    grid = (M,)
    rmsnorm_gelu_kernel[grid](
        x, y, weight,
        x.stride(0), x.stride(1),
        y.stride(0), y.stride(1),
        N, eps,
        BLOCK_SIZE=BLOCK_SIZE,
        num_warps=8
    )
    return y

# 3. CUSTOM OP: Make torch.compile aware of your Triton kernel
@torch.library.custom_op("mylib::rmsnorm_gelu", mutates_args=())
def rmsnorm_gelu_custom(x: torch.Tensor, weight: torch.Tensor) -> torch.Tensor:
    return rmsnorm_gelu_triton(x, weight)

@rmsnorm_gelu_custom.register_fake
def _(x, weight):
    return torch.empty_like(x)

def torch_compile_graph(x, weight):
    """Now torch.compile can fuse this with surrounding ops"""
    y = torch.ops.mylib.rmsnorm_gelu.default(x, weight)
    return y * 2.0 + 1.0  # This +1.0 *2.0 will fuse with the custom kernel

torch_compile_graph = torch.compile(torch_compile_graph, fullgraph=True)

# Benchmark
def benchmark():
    B, D = 128, 4096
    x = torch.randn(B, D, device=device, dtype=torch.float16)
    w = torch.randn(D, device=device, dtype=torch.float16)
    b = torch.randn(D, device=device, dtype=torch.float16)
    
    # Warmup
    for _ in range(10):
        unfused_layer_norm_gelu(x, w, b)
        fused_layer_norm_gelu(x, w, b)
        rmsnorm_gelu_triton(x, w)
    
    torch.cuda.synchronize()
    
    def timeit(fn, *args):
        torch.cuda.synchronize()
        t0 = time.time()
        for _ in range(100):
            fn(*args)
        torch.cuda.synchronize()
        return (time.time() - t0) * 10  # ms per run
    
    t_unfused = timeit(unfused_layer_norm_gelu, x, w, b)
    t_compiled = timeit(fused_layer_norm_gelu, x, w, b)
    t_triton = timeit(rmsnorm_gelu_triton, x, w)
    
    print(f"Input: [{B}, {D}] fp16")
    print(f"Unfused PyTorch:     {t_unfused:.3f} ms")
    print(f"torch.compile:       {t_compiled:.3f} ms  |  {t_unfused/t_compiled:.2f}x speedup")
    print(f"Handwritten Triton:  {t_triton:.3f} ms  |  {t_unfused/t_triton:.2f}x speedup")
    
    # Check correctness
    y1 = unfused_layer_norm_gelu(x, w, b)
    y2 = fused_layer_norm_gelu(x, w, b)
    print(f"torch.compile max diff: {torch.max(torch.abs(y1 - y2)).item():.2e}")

if __name__ == "__main__":
    if device == "cuda":
        print("Torch:", torch.__version__)
        print("Triton:", triton.__version__)
        benchmark()
    else:
        print("CUDA required for Triton. Run on GPU machine.")