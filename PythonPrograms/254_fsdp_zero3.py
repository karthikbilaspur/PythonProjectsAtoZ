import os
import functools
import torch
import torch.nn as nn
import torch.distributed as dist
import torch.multiprocessing as mp
from torch.distributed.fsdp import FullyShardedDataParallel as FSDP
from torch.distributed.fsdp import ShardingStrategy, MixedPrecision, CPUOffload
from torch.distributed.fsdp.wrap import transformer_auto_wrap_policy
from torch.distributed.algorithms._checkpoint.checkpoint_wrapper import (
    checkpoint_wrapper,
    CheckpointImpl,
    apply_activation_checkpointing,
)

def setup(rank, world_size):
    os.environ['MASTER_ADDR'] = 'localhost'
    os.environ['MASTER_PORT'] = '12355'
    dist.init_process_group("nccl", rank=rank, world_size=world_size)
    torch.cuda.set_device(rank)

def cleanup():
    dist.destroy_process_group()

class TransformerBlock(nn.Module):
    """Typical Llama-style block for wrapping demo"""
    def __init__(self, dim):
        super().__init__()
        self.attn = nn.MultiheadAttention(dim, 8, batch_first=True)
        self.mlp = nn.Sequential(
            nn.Linear(dim, dim * 4),
            nn.GELU(),
            nn.Linear(dim * 4, dim)
        )
        self.norm1 = nn.LayerNorm(dim)
        self.norm2 = nn.LayerNorm(dim)

    def forward(self, x):
        x = x + self.attn(self.norm1(x), self.norm1(x), self.norm1(x))[0]
        x = x + self.mlp(self.norm2(x))
        return x

class Model(nn.Module):
    def __init__(self, dim=4096, n_layers=32):
        super().__init__()
        self.embed = nn.Embedding(32000, dim)
        self.layers = nn.ModuleList([TransformerBlock(dim) for _ in range(n_layers)])
        self.norm = nn.LayerNorm(dim)
        self.head = nn.Linear(dim, 32000)

    def forward(self, x):
        x = self.embed(x)
        for layer in self.layers:
            x = layer(x)
        return self.head(self.norm(x))

def build_fsdp_model_zero3(rank):
    """ZeRO-3: shard params, grads, optim states. Full shard per layer"""

    # 1. Mixed precision: compute in bf16, reduce grads in fp32 for stability
    mp_policy = MixedPrecision(
        param_dtype=torch.bfloat16,
        reduce_dtype=torch.float32,
        buffer_dtype=torch.bfloat16,
    )

    # 2. Auto wrap policy: put each TransformerBlock in its own FSDP unit
    # This is key for ZeRO-3. Each block gets sharded separately, so during
    # backward only 1 block's full params are gathered at a time
    auto_wrap_policy = functools.partial(
        transformer_auto_wrap_policy,
        transformer_layer_cls={TransformerBlock},
    )

    # 3. CPU offload: move params to CPU when not in use. Use for 70B+ on A100 40GB
    cpu_offload = CPUOffload(offload_params=True) # Set False if you have enough HBM

    model = Model().to(rank)

    # 4. Wrap with FSDP ZeRO-3
    model = FSDP(
        model,
        auto_wrap_policy=auto_wrap_policy,
        mixed_precision=mp_policy,
        sharding_strategy=ShardingStrategy.FULL_SHARD, # This = ZeRO-3
        cpu_offload=cpu_offload,
        device_id=torch.cuda.current_device(),
        use_orig_params=True, # Required for torch.compile + FSDP
        limit_all_gathers=True, # Avoid OOM from too many all-gathers
    )

    # 5. Activation checkpointing: trade compute for memory
    # Recompute activations in backward instead of storing them
    non_reentrant_wrapper = functools.partial(
        checkpoint_wrapper,
        checkpoint_impl=CheckpointImpl.NO_REENTRANT,
    )
    check_fn = lambda submodule: isinstance(submodule, TransformerBlock)
    apply_activation_checkpointing(
        model, checkpoint_wrapper_fn=non_reentrant_wrapper, check_fn=check_fn
    )

    return model

def train(rank, world_size):
    setup(rank, world_size)

    model = build_fsdp_model_zero3(rank)
    optimizer = torch.optim.AdamW(model.parameters(), lr=2e-4, fused=True)

    # Dummy data
    batch_size = 4
    seq_len = 2048
    total_params = sum(p.numel() for p in model.parameters())

    if rank == 0:
        print(f"Model: {total_params * world_size / 1e9:.1f}B params total")
        print(f"Per GPU: {total_params / 1e9:.1f}B params | ZeRO-3 shards everything")

    model.train()
    for step in range(5):
        x = torch.randint(0, 32000, (batch_size, seq_len), device=rank)
        target = torch.randint(0, 32000, (batch_size, seq_len), device=rank)

        optimizer.zero_grad()
        out = model(x)
        loss = nn.functional.cross_entropy(out.view(-1, 32000), target.view(-1))
        loss.backward()

        # FSDP handles: 1. reduce-scatter grads 2. shard grads 3. optimizer step on shard
        optimizer.step()

        if rank == 0:
            mem = torch.cuda.max_memory_allocated() / 1e9
            print(f"Step {step} | Loss: {loss.item():.3f} | Mem: {mem:.1f} GB")

    cleanup()

def main():
    world_size = torch.cuda.device_count()
    mp.spawn(train, args=(world_size,), nprocs=world_size, join=True)

if __name__ == "__main__":
    main()