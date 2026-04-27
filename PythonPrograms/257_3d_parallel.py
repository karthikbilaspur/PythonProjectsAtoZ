import os
import math
import torch
import torch.nn as nn
import torch.distributed as dist
from torch.distributed.device_mesh import init_device_mesh
from torch.distributed.fsdp import FullyShardedDataParallel as FSDP
from torch.distributed.fsdp import ShardingStrategy, MixedPrecision
from torch.distributed.tensor.parallel import parallelize_module, ColwiseParallel, RowwiseParallel
from torch.distributed.pipelining import PipelineStage, ScheduleGPipe
from torch.distributed.pipelining.schedules import Schedule1F1B
from torch.nn.parallel import DistributedDataParallel as DDP

def setup_3d_parallel():
    dist.init_process_group("nccl")
    rank = dist.get_rank()
    world_size = dist.get_world_size()
    local_rank = int(os.environ["LOCAL_RANK"])
    torch.cuda.set_device(local_rank)
    return rank, world_size

class TransformerBlock(nn.Module):
    """Basic Llama block: Attn + MLP"""
    def __init__(self, dim, n_heads):
        super().__init__()
        self.attn_norm = nn.LayerNorm(dim)
        self.attn = nn.MultiheadAttention(dim, n_heads, batch_first=True)
        self.mlp_norm = nn.LayerNorm(dim)
        self.mlp = nn.Sequential(
            nn.Linear(dim, dim * 4),
            nn.GELU(),
            nn.Linear(dim * 4, dim)
        )

    def forward(self, x):
        x = x + self.attn(self.attn_norm(x), self.attn_norm(x), self.attn_norm(x))[0]
        x = x + self.mlp(self.mlp_norm(x))
        return x

class ModelStage(nn.Module):
    """One pipeline stage = several TransformerBlocks"""
    def __init__(self, dim, n_heads, n_layers):
        super().__init__()
        self.blocks = nn.ModuleList([TransformerBlock(dim, n_heads) for _ in range(n_layers)])

    def forward(self, x):
        for block in self.blocks:
            x = block(x)
        return x

def build_3d_model(tp_size: int, pp_size: int, dp_size: int):
    """
    3D parallel hierarchy:
    world_size = dp_size * tp_size * pp_size
    Example: 256 GPUs = DP=8 * TP=8 * PP=4
    """
    rank = dist.get_rank()
    world_size = dist.get_world_size()
    assert dp_size * tp_size * pp_size == world_size

    # 1. Create DeviceMesh: [dp, pp, tp] - order matters for collectives
    mesh_3d = init_device_mesh(
        "cuda",
        (dp_size, pp_size, tp_size),
        mesh_dim_names=("dp", "pp", "tp")
    )

    # Get sub-meshes for each parallelism type
    dp_mesh = mesh_3d["dp"]
    pp_mesh = mesh_3d["pp"]
    tp_mesh = mesh_3d["tp"]

    # Get my coordinates
    dp_rank = dp_mesh.get_local_rank()
    pp_rank = pp_mesh.get_local_rank()
    tp_rank = tp_mesh.get_local_rank()

    if rank == 0:
        print(f"3D Mesh: DP={dp_size}, PP={pp_size}, TP={tp_size} | Total: {world_size}")
        print(f"Rank {rank}: dp={dp_rank}, pp={pp_rank}, tp={tp_rank}")

    # 2. Model config for 100B scale: 80 layers, dim=8192, heads=64
    hidden_dim = 8192
    n_heads = 64
    n_layers_total = 80
    layers_per_pp_stage = n_layers_total // pp_size

    # 3. Build pipeline stage for this rank
    stage_module = ModelStage(hidden_dim, n_heads, layers_per_pp_stage)

    # 4. Apply Tensor Parallel to the stage using TP mesh
    # TP plan: ColumnParallel for first Linear, RowParallel for second
    tp_plan = {
        "blocks.*.mlp.0": ColwiseParallel(), # ColumnParallelLinear
        "blocks.*.mlp.2": RowwiseParallel(), # RowParallelLinear
        "blocks.*.attn.out_proj": RowwiseParallel(),
        "blocks.*.attn.in_proj_weight": ColwiseParallel(), # If using fused QKV
    }

    # Apply TP sharding - each GPU in TP group gets 1/tp_size of weights
    stage_module = parallelize_module(
        stage_module,
        tp_mesh,
        tp_plan
    )

    # 5. Wrap stage with PipelineStage for PP
    # Input: [batch, seq, hidden] for first stage, output same shape
    if pp_rank == 0:
        stage = PipelineStage(stage_module, pp_rank, n_microbatches=4,
                              input_args=(torch.randn(1, 2048, hidden_dim, device='cuda'),))
    else:
        stage = PipelineStage(stage_module, pp_rank, n_microbatches=4)

    # 6. Apply FSDP over DP mesh for ZeRO-3 data parallel
    # FSDP shards params across DP group. With TP, each DP rank has a full TP-sharded model
    mp_policy = MixedPrecision(param_dtype=torch.bfloat16, reduce_dtype=torch.float32)

    # Important: FSDP runs over DP mesh only, not TP or PP
    model = FSDP(
        stage.submod,
        device_mesh=dp_mesh, # Shard across DP only
        sharding_strategy=ShardingStrategy.FULL_SHARD, # ZeRO-3
        mixed_precision=mp_policy,
        use_orig_params=True,
    )

    # Update stage with FSDP-wrapped module
    stage.submod = model

    return stage, pp_mesh, tp_mesh, dp_mesh

def train_step(stage: PipelineStage, pp_mesh, batch, n_microbatches=4):
    """Run one 1F1B pipeline step across all stages"""
    rank = dist.get_rank()
    pp_rank = pp_mesh.get_local_rank()
    pp_world_size = pp_mesh.size()

    # Create 1F1B schedule
    schedule = Schedule1F1B(stage, n_microbatches=n_microbatches)

    # Only first stage has input, last stage has target
    if pp_rank == 0:
        losses = []
        schedule.step(batch) # PP runtime handles send/recv
    else:
        schedule.step()

    # DP all-reduce gradients across FSDP instances
    # FSDP already did reduce-scatter within DP group during backward
    return

def main():
    rank, world_size = setup_3d_parallel()

    # Config for 100B model on 256 GPUs: DP=8, TP=8, PP=4
    # Adjust based on your cluster
    if world_size == 8: # Single node test
        dp_size, tp_size, pp_size = 1, 2, 4
    elif world_size == 256:
        dp_size, tp_size, pp_size = 8, 8, 4
    else:
        dp_size, tp_size, pp_size = 1, 1, world_size

    # Build 3D parallel model
    stage, pp_mesh, tp_mesh, dp_mesh = build_3d_model(tp_size, pp_size, dp_size)

    # Optimizer: each DP rank has different FSDP shard, TP ranks have same optimizer state
    optimizer = torch.optim.AdamW(stage.submod.parameters(), lr=2e-4, fused=True)

    # Dummy batch: only DP rank 0, PP rank 0 has real data
    batch_size, seq_len, hidden_dim = 32, 2048, 8192
    if dp_mesh.get_local_rank() == 0 and pp_mesh.get_local_rank() == 0:
        batch = torch.randn(batch_size, seq_len, hidden_dim, device='cuda', dtype=torch.bfloat16)
    else:
        batch = None

    # Train loop
    for step in range(5):
        optimizer.zero_grad()
        train_step(stage, pp_mesh, batch, n_microbatches=8)
        optimizer.step()

        if rank == 0:
            mem = torch.cuda.max_memory_allocated() / 1e9
            total_params = sum(p.numel() for p in stage.submod.parameters()) * dp_size * tp_size
            print(f"Step {step} | Mem: {mem:.1f}GB | Model: {total_params/1e9:.1f}B params")

    dist.destroy_process_group()

if __name__ == "__main__":
    main()