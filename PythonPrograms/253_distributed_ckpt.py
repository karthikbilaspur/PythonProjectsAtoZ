import os
import time
import torch
import torch.nn as nn
import torch.distributed as dist
import torch.distributed.checkpoint as dcp
from torch.distributed.fsdp import FullyShardedDataParallel as FSDP
from torch.distributed.fsdp import ShardingStrategy, CPUOffload
from torch.distributed.checkpoint.optimizer import load_sharded_optimizer_state_dict
from torch.distributed.checkpoint.state_dict import get_state_dict, set_state_dict

def setup_distributed():
    dist.init_process_group("nccl")
    local_rank = int(os.environ["LOCAL_RANK"])
    torch.cuda.set_device(local_rank)
    return local_rank

class ToyModel(nn.Module):
    """Use a big model to simulate 1TB scale. Each rank holds ~TB/world_size params"""
    def __init__(self, hidden_dim=8192, num_layers=64):
        super().__init__()
        self.layers = nn.ModuleList([
            nn.Sequential(
                nn.Linear(hidden_dim, hidden_dim * 4),
                nn.GELU(),
                nn.Linear(hidden_dim * 4, hidden_dim)
            ) for _ in range(num_layers)
        ])
    
    def forward(self, x):
        for layer in self.layers:
            x = layer(x) + x
        return x

def get_fsdp_model():
    model = ToyModel().cuda()
    model = FSDP(
        model,
        sharding_strategy=ShardingStrategy.FULL_SHARD,
        cpu_offload=CPUOffload(offload_params=False),
        use_orig_params=True,  # Required for torch.compile + FSDP
    )
    return model

def save_sharded_checkpoint(model, optimizer, step, path):
    """Save checkpoint with each rank writing its shard in parallel"""
    rank = dist.get_rank()
    
    # 1. Get state_dict with FSDP handling sharding
    model_state_dict, optim_state_dict = get_state_dict(model, optimizer)
    
    state_dict = {
        "model": model_state_dict,
        "optim": optim_state_dict,
        "step": step,
        "rng": torch.get_rng_state(),  # For reproducibility
    }
    
    # 2. Use dcp.save - each rank writes only its shards
    # StorageWriter uses async writes + direct IO for 1TB+ scale
    storage_writer = dcp.FileSystemWriter(
        path,
        thread_count=8,  # Parallel file writes per rank
        single_file_per_rank=True,  # 1 file per rank instead of thousands
    )
    
    t0 = time.time()
    dcp.save(state_dict=state_dict, storage_writer=storage_writer)
    dist.barrier()
    dt = time.time() - t0
    
    if rank == 0:
        # Rough size calc
        total_params = sum(p.numel() for p in model.parameters()) * dist.get_world_size()
        gb = total_params * 4 / 1e9  # fp32
        print(f"Saved checkpoint: {path} | ~{gb:.1f} GB | {dt:.1f}s | {gb/dt:.1f} GB/s")
    
    return path

def load_sharded_checkpoint(model, optimizer, path):
    """Load checkpoint with each rank loading only shards it needs"""
    rank = dist.get_rank()
    
    # 1. Get current state_dict structure for FSDP to map shards correctly
    model_state_dict, optim_state_dict = get_state_dict(model, optimizer)
    
    state_dict = {
        "model": model_state_dict,
        "optim": optim_state_dict,
        "step": 0,
    }
    
    # 2. StorageReader automatically handles sharding - each rank reads only its data
    storage_reader = dcp.FileSystemReader(path)
    
    t0 = time.time()
    dcp.load(state_dict=state_dict, storage_reader=storage_reader)
    
    # 3. Push loaded state back into FSDP model/optim
    set_state_dict(
        model,
        optimizer,
        model_state_dict=state_dict["model"],
        optim_state_dict=state_dict["optim"],
    )
    
    dist.barrier()
    dt = time.time() - t0
    
    if rank == 0:
        total_params = sum(p.numel() for p in model.parameters()) * dist.get_world_size()
        gb = total_params * 4 / 1e9
        print(f"Loaded checkpoint: {path} | ~{gb:.1f} GB | {dt:.1f}s | {gb/dt:.1f} GB/s")
    
    return state_dict["step"]

def main():
    local_rank = setup_distributed()
    rank = dist.get_rank()
    world_size = dist.get_world_size()
    
    # 1. Build FSDP model - params sharded across GPUs
    model = get_fsdp_model()
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-4)
    
    if rank == 0:
        total_params = sum(p.numel() for p in model.parameters()) * world_size
        print(f"Model: {total_params/1e9:.1f}B params total | {total_params/1e9/world_size:.1f}B per rank")
    
    # 2. Dummy training step
    x = torch.randn(4, 8192, device="cuda")
    out = model(x)
    loss = out.sum()
    loss.backward()
    optimizer.step()
    optimizer.zero_grad()
    
    # 3. Save sharded checkpoint
    ckpt_dir = "/scratch/checkpoints/step_1000"
    if rank == 0 and not os.path.exists(ckpt_dir):
        os.makedirs(ckpt_dir, exist_ok=True)
    dist.barrier()
    
    save_sharded_checkpoint(model, optimizer, step=1000, path=ckpt_dir)
    
    # 4. Load to verify - reset model first
    for p in model.parameters():
        p.data.zero_()
    
    loaded_step = load_sharded_checkpoint(model, optimizer, ckpt_dir)
    if rank == 0:
        print(f"Successfully resumed from step {loaded_step}")
    
    dist.destroy_process_group()

if __name__ == "__main__":
    main()