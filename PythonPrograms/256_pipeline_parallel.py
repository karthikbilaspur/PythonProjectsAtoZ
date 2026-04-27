import os
import torch
import torch.nn as nn
import torch.distributed as dist
from torch.distributed import ReduceOp
from typing import List, Callable
from collections import defaultdict

def setup_pp():
    dist.init_process_group("nccl")
    rank = dist.get_rank()
    world_size = dist.get_world_size()
    local_rank = int(os.environ["LOCAL_RANK"])
    torch.cuda.set_device(local_rank)
    return rank, world_size

class PipelineStage(nn.Module):
    """Wrapper for a stage. Handles send/recv to prev/next rank"""
    def __init__(self, module: nn.Module, stage_id: int, num_stages: int):
        super().__init__()
        self.module = module.cuda()
        self.stage_id = stage_id
        self.num_stages = num_stages
        self.is_first = stage_id == 0
        self.is_last = stage_id == num_stages - 1
        self.prev_rank = stage_id - 1 if not self.is_first else None
        self.next_rank = stage_id + 1 if not self.is_last else None

    def recv_forward(self, tensor_shape):
        """Recv activations from previous stage"""
        if self.is_first:
            return None
        tensor = torch.empty(tensor_shape, device='cuda', requires_grad=True)
        dist.recv(tensor, src**256_pipeline_parallel.py** - GPipe-style pipeline parallelism with 1F1B schedule

Pipeline Parallelism splits model layers across GPUs. GPipe breaks the minibatch into microbatches and schedules them to hide the pipeline bubble. 1F1B = "one forward, one backward" keeps activation memory ~constant.

This implements a simple PP runtime with rank-to-rank sends/recvs and 1F1B scheduling like DeepSpeed/Megatron.

### 256_pipeline_parallel.py
```python
import os
import time
import torch
import torch.nn as nn
import torch.distributed as dist
from typing import List, Tuple

def setup_pp():
    dist.init_process_group("nccl")
    rank = dist.get_rank()
    world_size = dist.get_world_size()
    local_rank = int(os.environ["LOCAL_RANK"])
    torch.cuda.set_device(local_rank)
    return rank, world_size

def get_pp_ranks():
    """In PP, rank i sends to i+1 and receives from i-1"""
    rank = dist.get_rank()
    world_size = dist.get_world_size()
    prev_rank = rank - 1 if rank > 0 else None
    next_rank = rank + 1 if rank < world_size - 1 else None
    return prev_rank, next_rank

class PipelineStage(nn.Module):
    """Wraps a subset of layers for one PP stage"""
    def __init__(self, layers: nn.ModuleList):
        super().__init__()
        self.layers = layers

    def forward(self, x):
        for layer in self.layers:
            x = layer(x)
        return x

class Microbatch:
    def __init__(self, data, idx):
        self.data = data # Tensor or None
        self.idx = idx # Global microbatch id
        self.grad = None # Grad w.r.t data

def _send(tensor, dst, group):
    if dst is None: return
    dist.send(tensor, dst, group=group)

def _recv(src, shape, dtype, device, group):
    if src is None: return None
    tensor = torch.empty(shape, dtype=dtype, device=device)
    dist.recv(tensor, src, group=group)
    return tensor

class PipelineScheduler:
    """GPipe + 1F1B scheduler. Supports any number of stages and microbatches"""
    def __init__(self, stage: nn.Module, n_microbatches: int):
        self.stage = stage
        self.n_microbatches = n_microbatches
        self.rank, self.world_size = dist.get_rank(), dist.get_world_size()
        self.prev_rank, self.next_rank = get_pp_ranks()

        self.num_stages = self.world_size
        self.stage_id = self.rank
        self.is_first_stage = self.stage_id == 0
        self.is_last_stage = self.stage_id == self.num_stages - 1

        # Buffers for 1F1B
        self.fwd_cache: List[Tuple[int, torch.Tensor]] = [] # (mb_idx, activation)
        self.input_grads: List[torch.Tensor] = []

    def _forward_step(self, mb_idx: int, input_: torch.Tensor = None) -> torch.Tensor:
        """One forward for one microbatch"""
        if not self.is_first_stage:
            if input_ is None: # Need to recv
                # Shape inference: assume last cached shape or get from stage
                input_ = _recv(self.prev_rank, None, None, None, None) # Will be set by caller
        else:
            assert input_ is not None, "First stage needs input"

        input_.requires_grad_(True)
        output = self.stage(input_)

        # Cache for backward
        self.fwd_cache.append((mb_idx, input_))

        if not self.is_last_stage:
            _send(output.detach(), self.next_rank, None)
            return None
        else:
            return output # Last stage returns loss input

    def _backward_step(self, mb_idx: int, grad_output: torch.Tensor = None) -> torch.Tensor:
        """One backward for one microbatch"""
        if not self.is_last_stage:
            if grad_output is None:
                grad_output = _recv(self.next_rank, None, None, None, None)
        else:
            assert grad_output is not None, "Last stage needs grad from loss"

        # Find cached activation
        mb_idx_cache, input_tensor = self.fwd_cache.pop(0)
        assert mb_idx_cache == mb_idx, f"Microbatch mismatch {mb_idx_cache} vs {mb_idx}"

        # Backward
        output = self.stage(input_tensor)
        torch.autograd.backward(output, grad_tensors=grad_output)

        grad_input = input_tensor.grad
        if not self.is_first_stage:
            _send(grad_input, self.prev_rank, None)
            return None
        else:
            return grad_input

    def run_1f1b(self, batch: torch.Tensor = None, loss_fn=None) -> float:
        """1F1B schedule: minimize bubble + activation memory

        Timeline for 4 stages, 8 microbatches:
        Stage0: F0 F1 F2 F3 B0 F4 B1 F5 B2 F6 B3 F7 B4 B5 B6 B7
        Stage1: F0 F1 F2 F3 B0 F4 B1 F5 B2 F6 B3 F7 B4 B5 B6
        Stage2: F0 F1 F2 F3 B0 F4 B1 F5 B2 F6 B3 F7 B4 B5
        Stage3: F0 F1 F2 F3 B0 F4 B1 F5 B2 F6 B3 F7 B4
        """
        num_warmup = self.num_stages - self.stage_id - 1
        num_1f1b = self.n_microbatches - num_warmup

        # Track shapes for recv
        input_shape, dtype, device = None, None, None
        if self.is_first_stage:
            microbatch_size = batch.shape[0] // self.n_microbatches
            batch_chunks = torch.chunk(batch, self.n_microbatches, dim=0)
        else:
            batch_chunks = [None] * self.n_microbatches

        outputs = [None] * self.n_microbatches
        losses = []

        # Phase 1: Warmup forward passes
        for mb_idx in range(num_warmup):
            inp = batch_chunks[mb_idx] if self.is_first_stage else None
            if not self.is_first_stage and input_shape is None:
                # First recv to infer shape
                inp = _recv(self.prev_rank, None, torch.bfloat16, 'cuda', None)
                input_shape, dtype, device = inp.shape, inp.dtype, inp.device
            out = self._forward_step(mb_idx, inp)
            if self.is_last_stage:
                outputs[mb_idx] = out

        # Phase 2: 1F1B steady state
        for mb_idx in range(num_1f1b):
            fwd_idx = num_warmup + mb_idx
            bwd_idx = mb_idx

            # Forward
            inp = batch_chunks[fwd_idx] if self.is_first_stage else None
            out = self._forward_step(fwd_idx, inp)
            if self.is_last_stage:
                outputs[fwd_idx] = out

            # Backward
            if self.is_last_stage:
                loss = loss_fn(outputs[bwd_idx])
                losses.append(loss.detach())
                grad = torch.ones_like(outputs[bwd_idx])
                grad = torch.autograd.grad(loss, outputs[bwd_idx], grad_outputs=grad)[0]
            else:
                grad = None
            self._backward_step(bwd_idx, grad)

        # Phase 3: Cooldown backward passes
        for mb_idx in range(num_1f1b, self.n_microbatches):
            if self.is_last_stage:
                loss = loss_fn(outputs[mb_idx])
                losses.append(loss.detach())
                grad = torch.ones_like(outputs[mb_idx])
                grad = torch.autograd.grad(loss, outputs[mb_idx], grad_outputs=grad)[0]
            else:
                grad = None
            self._backward_step(mb_idx, grad)

        if self.is_last_stage:
            return torch.stack(losses).mean().item()
        return 0.0

# Demo: 4-stage pipeline
class TinyBlock(nn.Module):
    def __init__(self, dim):
        super().__init__()
        self.fc1 = nn.Linear(dim, dim * 4)
        self.fc2 = nn.Linear(dim * 4, dim)
        self.act = nn.GELU()
    def forward(self, x):
        return self.fc2(self.act(self.fc1(x)))

def build_pp_model(n_stages: int, layers_per_stage: int, dim: int):
    rank = dist.get_rank()
    assert rank < n_stages, "More ranks than stages"

    layers = nn.ModuleList([TinyBlock(dim) for _ in range(layers_per_stage)])
    stage = PipelineStage(layers).to('cuda', dtype=torch.bfloat16)
    return stage

def main():
    rank, world_size = setup_pp()

    # Config: 4 stages, 3 layers each = 12 layer model
    n_stages = world_size
    layers_per_stage = 3
    hidden_dim = 4096
    batch_size = 32
    n_microbatches = 8
    seq_len = 512

    stage = build_pp_model(n_stages, layers_per_stage, hidden_dim)
    scheduler = PipelineScheduler(stage, n_microbatches)
    optimizer = torch.optim.AdamW(stage.parameters(), lr=1e-4)

    # Only rank 0 has input data
    if rank == 0:
        batch = torch.randn(batch_size, seq_len, hidden_dim, device='cuda', dtype=torch.bfloat16)
        print(f"PP: {n_stages} stages | {n_microbatches} microbatches | Batch {batch_size}")
    else:
        batch = None

    # Loss only on last stage
    loss_fn = nn.MSELoss() if rank == world_size - 1 else None
    if loss_fn:
        target = torch.randn(batch_size // n_microbatches, seq_len, hidden_dim,
                           device='cuda', dtype=torch.bfloat16)
        loss_fn = lambda x: nn.functional.mse_loss(x, target)

    # Train step
    optimizer.zero_grad()
    t0 = time.time()
    loss = scheduler.run_1f1b(batch, loss_fn)
    optimizer.step()
    dt = time.time() - t0

    if rank == world_size - 1:
        mem = torch.cuda.max_memory_allocated() / 1e9
        print(f"Step done | Loss: {loss:.4f} | Time: {dt:.2f}s | Mem: {mem:.1f}GB")

    dist.destroy_process_group()

if __name__ == "__main__":
    main()