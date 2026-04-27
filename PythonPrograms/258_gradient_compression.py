import os
import torch
import torch.nn as nn
import torch.distributed as dist
from torch.optim.optimizer import Optimizer
from typing import List

def setup_dist():
    dist.init_process_group("nccl")
    rank = dist.get_rank()
    world_size = dist.get_world_size()
    torch.cuda.set_device(rank)
    return rank, world_size

class PowerSGDState:
    """Per-tensor state for PowerSGD compression"""
    def __init__(self, rank: int, device):
        self.rank = rank
        self.device = device
        self.q = None # Orthogonal matrix [n, r] for error feedback
        self.step = 0

    def init_q(self, n_cols: int):
        if self.q is None:
            self.q = torch.randn(n_cols, self**258_gradient_compression.py** - PowerSGD: low-rank gradient compression for 10-100x less communication

PowerSGD compresses gradients by doing low-rank factorization before all-reduce. Instead of syncing full `M x N` gradients, you sync `M x r + r x N` where `r=1` to `r=8`. For a 4096x4096 layer, rank-4 PowerSGD cuts comm from 64MB to 0.13MB = 500x.

Used in Meta's DLRM and Llama training at scale. Works best for large MLPs, less useful for attention.

### 258_gradient_compression.py
```python
import os
import time
import torch
import torch.nn as nn
import torch.distributed as dist
from torch.optim.optimizer import Optimizer
from typing import List, Dict

def setup_distributed():
    dist.init_process_group("nccl")
    rank = dist.get_rank()
    world_size = dist.get_world_size()
    local_rank = int(os.environ["LOCAL_RANK"])
    torch.cuda.set_device(local_rank)
    return rank, world_size

class PowerSGDState:
    """Per-parameter state for PowerSGD compression"""
    def __init__(self, shape: torch.Size, rank: int, device):
        self.rank = rank
        m, n = shape
        # Q is orthogonal: m x r
        self.q = torch.randn(m, rank, device=device)
        self.q, _ = torch.linalg.qr(self.q) # Orthonormalize

class PowerSGDCompressedGrad:
    """Compressed gradient: P = Q @ Qt @ G, we only sync Qt @ G"""
    def __init__(self, q: torch.Tensor, p: torch.Tensor):
        self.q = q # m x r, orthogonal
        self.p = p # r x n, compressed grad

class PowerSGDCompressor:
    """Low-rank gradient compression using power iteration"""

    def __init__(self, rank: int = 4, min_compression_ratio: float = 0.5):
        """
        Args:
            rank: Target rank for compression. r=1 to r=8 typical
            min_compression_ratio: Only compress if (m*r + r*n) / (m*n) < ratio
        """
        self.rank = rank
        self.min_compression_ratio = min_compression_ratio
        self.state: Dict[torch.Tensor, PowerSGDState] = {}

    def _should_compress(self, shape: torch.Size) -> bool:
        if len(shape)!= 2:
            return False # Only 2D tensors
        m, n = shape
        if min(m, n) < self.rank:
            return False # Rank too large
        compression_ratio = (m * self.rank + self.rank * n) / (m * n)
        return compression_ratio < self.min_compression_ratio

    def compress(self, grad: torch.Tensor) -> PowerSGDCompressedGrad:
        """Compress gradient using 1 step of power iteration"""
        if not self._should_compress(grad.shape):
            return grad # Return uncompressed

        if grad not in self.state:
            self.state[grad] = PowerSGDState(grad.shape, self.rank, grad.device)

        state = self.state[grad]
        m, n = grad.shape
        r = self.rank

        # Power iteration: P = Q^T @ G, then orthonormalize
        # This finds top-r singular vectors of G
        p = state.q.T @ grad # r x n, compressed
        # Update Q for next iteration: Q = G @ P^T, then QR
        q, _ = torch.linalg.qr(grad @ p.T) # m x r
        state.q.copy_(q)

        return PowerSGDCompressedGrad(state.q, p)

    def decompress(self, compressed: PowerSGDCompressedGrad) -> torch.Tensor:
        """Decompress: G_approx = Q @ P"""
        if isinstance(compressed, torch.Tensor):
            return compressed # Wasn't compressed
        return compressed.q @ compressed.p

    def all_reduce_compressed(self, compressed_list: List[PowerSGDCompressedGrad]):
        """All-reduce only the P matrices, not full gradients"""
        if not dist.is_initialized() or dist.get_world_size() == 1:
            return

        # Separate compressed and uncompressed
        p_tensors = []
        q_refs = []
        uncompressed = []

        for i, c in enumerate(compressed_list):
            if isinstance(c, PowerSGDCompressedGrad):
                p_tensors.append(c.p)
                q_refs.append(c.q)
            else:
                uncompressed.append((i, c))

        # Batch all-reduce all P tensors together
        if p_tensors:
            flat = torch.cat([p.flatten() for p in p_tensors])
            dist.all_reduce(flat, op=dist.ReduceOp.SUM)
            flat.div_(dist.get_world_size()) # Average

            # Unflatten back
            offset = 0
            for p in p_tensors:
                numel = p.numel()
                p.copy_(flat[offset:offset+numel].view_as(p))
                offset += numel

        # All-reduce uncompressed normally
        for _, tensor in uncompressed:
            dist.all_reduce(tensor, op=dist.ReduceOp.SUM)
            tensor.div_(dist.get_world_size())

class PowerSGD_Optimizer(Optimizer):
    """AdamW with PowerSGD gradient compression"""

    def __init__(self, params, lr=1e-3, betas=(0.9, 0.999), eps=1e-8, weight_decay=0.01,
                 rank=4, min_compression_ratio=0.5):
        defaults = dict(lr=lr, betas=betas, eps=eps, weight_decay=weight_decay)
        super().__init__(params, defaults)
        self.compressor = PowerSGDCompressor(rank, min_compression_ratio)
        self.error_feedback: Dict[torch.Tensor, torch.Tensor] = {} # Error feedback buffer

    def step(self, closure=None):
        loss = None
        if closure is not None:
            loss = closure()

        # 1. Compress all gradients with error feedback
        compressed_grads = []
        grad_tensors = []

        for group in self.param_groups:
            for p in group['params']:
                if p.grad is None:
                    continue

                # Error feedback: add error from last step
                if p in self.error_feedback:
                    p.grad.add_(self.error_feedback[p])

                grad_tensors.append(p.grad)
                compressed = self.compressor.compress(p.grad)
                compressed_grads.append(compressed)

        # 2. All-reduce compressed gradients
        self.compressor.all_reduce_compressed(compressed_grads)

        # 3. Decompress and compute error feedback
        for i, p in enumerate([p for g in self.param_groups for p in g['params'] if p.grad is not None]):
            decompressed = self.compressor.decompress(compressed_grads[i])
            # Error feedback = original_grad - decompressed_grad
            self.error_feedback[p] = grad_tensors[i] - decompressed
            p.grad.copy_(decompressed)

        # 4. Normal AdamW update
        for group in self.param_groups:
            for p in group['params']:
                if p.grad is None:
                    continue
                state = self.state[p]
                if len(state) == 0:
                    state['step'] = 0
                    state['exp_avg'] = torch.zeros_like(p)
                    state['exp_avg_sq'] = torch.zeros_like(p)

                exp_avg, exp_avg_sq = state['exp_avg'], state['exp_avg_sq']
                beta1, beta2 = group['betas']
                state['step'] += 1

                # Weight decay
                if group['weight_decay']!= 0:
                    p.data.mul_(1 - group['lr'] * group['weight_decay'])

                # Adam update
                exp_avg.mul_(beta1).add_(p.grad, alpha=1 - beta1)
                exp_avg_sq.mul_(beta2).addcmul_(p.grad, p.grad, value=1 - beta2)

                bias_correction1 = 1 - beta1 ** state['step']
                bias_correction2 = 1 - beta2 ** state['step']
                step_size = group['lr'] / bias_correction1
                bias_correction2_sqrt = math.sqrt(bias_correction2)

                denom = (exp_avg_sq.sqrt() / bias_correction2_sqrt).add_(group['eps'])
                p.data.addcdiv_(exp_avg, denom, value=-step_size)

        return loss

# Demo: Compare bandwidth with/without PowerSGD
def benchmark():
    rank, world_size = setup_distributed()

    # Simulate a 100B model layer: 8192 x 32768
    dim1, dim2 = 8192, 32768
    model = nn.Linear(dim1, dim2, bias=False).cuda().to(torch.bfloat16)
    model = nn.parallel.DistributedDataParallel(model)

    # Baseline: normal DDP
    optimizer_baseline = torch.optim.AdamW(model.parameters(), lr=1e-3)
    # PowerSGD: rank-4 compression
    optimizer_powersgd = PowerSGD_Optimizer(model.parameters(), lr=1e-3, rank=4)

    x = torch.randn(32, dim1, device='cuda', dtype=torch.bfloat16)
    target = torch.randn(32, dim2, device='cuda', dtype=torch.bfloat16)

    def time_step(optimizer, name):
        torch.cuda.synchronize()
        t0 = time.time()
        for _ in range(10):
            optimizer.zero_grad()
            out = model(x)
            loss = nn.functional.mse_loss(out, target)
            loss.backward()
            optimizer.step()
        torch.cuda.synchronize()
        dt = (time.time() - t0) / 10
        return dt

    t_baseline = time_step(optimizer_baseline, "DDP")
    t_powersgd = time_step(optimizer_powersgd, "PowerSGD")

    if rank == 0:
        grad_size_mb = dim1 * dim2 * 2 / 1e6 # bf16
        compressed_size_mb = (dim1 * 4 + 4 * dim2) * 2 / 1e6
        print(f"Gradient size: {grad_size_mb:.1f} MB")
        print(f"PowerSGD rank-4: {compressed_size_mb:.1f} MB | {grad_size_mb/compressed_size_mb:.1f}x compression")
        print(f"DDP time: {t_baseline*1000:.1f} ms/step")
        print(f"PowerSGD time: {t_powersgd*1000:.1f} ms/step | {t_baseline/t_powersgd:.2f}x speedup")

    dist.destroy_process_group()

if __name__ == "__main__":
    import math
    benchmark()