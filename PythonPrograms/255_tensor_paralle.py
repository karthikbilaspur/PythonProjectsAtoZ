import os
import math
import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.distributed as dist
from torch.distributed import ReduceOp

def setup_tp():
    dist.init_process_group("nccl")
    rank = dist.get_rank()
    world_size = dist.get_world_size()
    local_rank = int(os.environ["LOCAL_RANK"])
    torch.cuda.set_device(local_rank)
    return rank, world_size

def divide(numerator, denominator):
    assert numerator % denominator == 0, f"{numerator} not divisible by {denominator}"
    return numerator // denominator

# 1. Megatron TP communication primitives
def copy_to_tensor_model_parallel_region(input_):
    """Forward: identity. Backward: all-reduce grads across TP group"""
    if not dist.is_initialized() or dist.get_world_size() == 1:
        return input_
    return _CopyToModelParallelRegion.apply(input_)

def gather_from_tensor_model_parallel_region(input_):
    """Forward: all-gather. Backward: reduce-scatter grads"""
    if not dist.is_initialized() or dist.get_world_size() == 1:
        return input_
    return _GatherFromModelParallelRegion.apply(input_)

def reduce_from_tensor_model_parallel_region(input_):
    """Forward: all-reduce. Backward: identity"""
    if not dist.is_initialized() or dist.get_world_size() == 1:
        return input_
    return _ReduceFromModelParallelRegion.apply(input_)

class _CopyToModelParallelRegion(torch.autograd.Function):
    @staticmethod
    def forward(ctx, input_):
        return input_

    @staticmethod
    def backward(ctx, grad_output):
        dist.all_reduce(grad_output, op=ReduceOp.SUM)
        return grad_output

class _GatherFromModelParallelRegion(torch.autograd.Function):
    @staticmethod
    def forward(ctx, input_):
        world_size = dist.get_world_size()
        ctx.input_shape = input_.shape
        output = [torch.empty_like(input_) for _ in range(world_size)]
        dist.all_gather(output, input_)
        return torch.cat(output, dim=-1)

    @staticmethod
    def backward(ctx, grad_output):
        world_size = dist.get_world_size()
        rank = dist.get_rank()
        grad_chunks = torch.chunk(grad_output, world_size, dim=-1)
        return grad_chunks[rank]

class _ReduceFromModelParallelRegion(torch.autograd.Function):
    @staticmethod
    def forward(ctx, input_):
        dist.all_reduce(input_, op=ReduceOp.SUM)
        return input_

    @staticmethod
    def backward(ctx, grad_output):
        return grad_output

# 2. Megatron TP Layers
class ColumnParallelLinear(nn.Module):
    """Linear layer with column parallelism. Y = XA, A is split along columns.

    Forward: Each GPU computes Y_i = X @ A_i, then all-gather to get full Y.
    Backward: All-reduce dX, split dA. Weight shape: [in_features, out_features // tp_size]
    """
    def __init__(self, in_features, out_features, bias=True, gather_output=True):
        super().__init__()
        self.tp_size = dist.get_world_size() if dist.is_initialized() else 1
        self.tp_rank = dist.get_rank() if dist.is_initialized() else 0

        self.in_features = in_features
        self.out_features = out_features
        self.out_features_per_partition = divide(out_features, self.tp_size)
        self.gather_output = gather_output

        self.weight = nn.Parameter(torch.empty(
            self.out_features_per_partition, self.in_features,
            device=torch.cuda.current_device(), dtype=torch.bfloat16
        ))
        if bias:
            self.bias = nn.Parameter(torch.empty(
                self.out_features_per_partition,
                device=torch.cuda.current_device(), dtype=torch.bfloat16
            ))
        else:
            self.register_parameter('bias', None)
        self.reset_parameters()

    def reset_parameters(self):
        nn.init.kaiming_uniform_(self.weight, a=math.sqrt(5))
        if self.bias is not None:
            fan_in = self.in_features
            bound = 1 / math.sqrt(fan_in)
            nn.init.uniform_(self.bias, -bound, bound)

    def forward(self, input_):
        # Input: [b, s, h], Weight: [h, h/tp] -> Output: [b, s, h/tp]
        input_parallel = copy_to_tensor_model_parallel_region(input_)
        output_parallel = F.linear(input_parallel, self.weight, self.bias)
        if self.gather_output:
            output = gather_from_tensor_model_parallel_region(output_parallel)
        else:
            output = output_parallel
        return output

class RowParallelLinear(nn.Module):
    """Linear layer with row parallelism. Y = XA, A is split along rows.

    Forward: Each GPU computes Y_i = X_i @ A_i, then all-reduce to sum partial Y.
    Backward: All-gather dX, each GPU gets full dA for its shard.
    Weight shape: [in_features // tp_size, out_features]
    """
    def __init__(self, in_features, out_features, bias=True, input_is_parallel=False):
        super().__init__()
        self.tp_size = dist.get_world_size() if dist.is_initialized() else 1
        self.tp_rank = dist.get_rank() if dist.is_initialized() else 0

        self.in_features = in_features
        self.out_features = out_features
        self.in_features_per_partition = divide(in_features, self.tp_size)
        self.input_is_parallel = input_is_parallel

        self.weight = nn.Parameter(torch.empty(
            self.out_features, self.in_features_per_partition,
            device=torch.cuda.current_device(), dtype=torch.bfloat16
        ))
        if bias:
            self.bias = nn.Parameter(torch.empty(
                self.out_features,
                device=torch.cuda.current_device(), dtype=torch.bfloat16
            ))
        else:
            self.register_parameter('bias', None)
        self.reset_parameters()

    def reset_parameters(self):
        nn.init.kaiming_uniform_(self.weight, a=math.sqrt(5))
        if self.bias is not None:
            fan_in = self.in_features
            bound = 1 / math.sqrt(fan_in)
            nn.init.uniform_(self.bias, -bound, bound)

    def forward(self, input_):
        # Input: [b, s, h/tp], Weight: [h, h/tp] -> Output: [b, s, h]
        if not self.input_is_parallel:
            input_parallel = torch.chunk(input_, self.tp_size, dim=-1)[self.tp_rank]
        else:
            input_parallel = input_

        output_parallel = F.linear(input_parallel, self.weight)
        output = reduce_from_tensor_model_parallel_region(output_parallel)
        if self.bias is not None:
            output = output + self.bias
        return output

class VocabParallelEmbedding(nn.Module):
    """Embedding sharded along vocab dimension"""
    def __init__(self, num_embeddings, embedding_dim):
        super().__init__()
        self.tp_size = dist.get_world_size() if dist.is_initialized() else 1
        self.tp_rank = dist.get_rank() if dist.is_initialized() else 0

        self.num_embeddings = num_embeddings
        self.vocab_size_per_partition = divide(num_embeddings, self.tp_size)
        self.vocab_start_idx = self.tp_rank * self.vocab_size_per_partition
        self.vocab_end_idx = self.vocab_start_idx + self.vocab_size_per_partition

        self.weight = nn.Parameter(torch.empty(
            self.vocab_size_per_partition, embedding_dim,
            device=torch.cuda.current_device(), dtype=torch.bfloat16
        ))
        self.reset_parameters()

    def reset_parameters(self):
        nn.init.normal_(self.weight, mean=0.0, std=0.02)

    def forward(self, input_):
        # Mask tokens not in this partition
        input_mask = (input_ < self.vocab_start_idx) | (input_ >= self.vocab_end_idx)
        masked_input = input_.clone() - self.vocab_start_idx
        masked_input[input_mask] = 0

        output_parallel = F.embedding(masked_input, self.weight)
        output_parallel[input_mask, :] = 0.0
        output = reduce_from_tensor_model_parallel_region(output_parallel)
        return output

# 3. MLP Block using Megatron TP
class TensorParallelMLP(nn.Module):
    """Megatron MLP: ColumnParallel -> GELU -> RowParallel"""
    def __init__(self, hidden_size, ffn_hidden_size):
        super().__init__()
        self.fc1 = ColumnParallelLinear(hidden_size, ffn_hidden_size, gather_output=False)
        self.fc2 = RowParallelLinear(ffn_hidden_size, hidden_size, input_is_parallel=True)
        self.act = nn.GELU()

    def forward(self, x):
        x = self.fc1(x) # [b, s, h] -> [b, s, 4h/tp], no all-gather yet
        x = self.act(x)
        x = self.fc2(x) # [b, s, 4h/tp] -> [b, s, h], all-reduce here
        return x

# 4. Attention with TP
class TensorParallelAttention(nn.Module):
    """QKV are ColumnParallel, Output is RowParallel"""
    def __init__(self, hidden_size, num_heads):
        super().__init__()
        self.tp_size = dist.get_world_size() if dist.is_initialized() else 1
        self.hidden_size = hidden_size
        self.num_heads = num_heads
        self.head_dim = hidden_size // num_heads
        self.num_heads_per_partition = divide(num_heads, self.tp_size)

        # QKV: [h, 3h] -> [h, 3h/tp]
        self.qkv = ColumnParallelLinear(hidden_size, 3 * hidden_size, gather_output=False)
        # Out: [h/tp, h]
        self.out = RowParallelLinear(hidden_size, hidden_size, input_is_parallel=True)

    def forward(self, x):
        b, s, h = x.shape
        qkv = self.qkv(x) # [b, s, 3h/tp]
        q, k, v = torch.chunk(qkv, 3, dim=-1)

        # Reshape for attention: [b, s, n_heads/tp, head_dim]
        q = q.view(b, s, self.num_heads_per_partition, self.head_dim)
        k = k.view(b, s, self.num_heads_per_partition, self.head_dim)
        v = v.view(b, s, self.num_heads_per_partition, self.head_dim)

        # Flash attention would go here. Using sdpa for simplicity
        out = F.scaled_dot_product_attention(
            q.transpose(1, 2), k.transpose(1, 2), v.transpose(1, 2), is_causal=True
        ) # [b, n_heads/tp, s, head_dim]
        out = out.transpose(1, 2).contiguous().view(b, s, -1) # [b, s, h/tp]

        return self.out(out) # All-reduce inside RowParallel

def main():
    rank, world_size = setup_tp()

    # Example: 8-way TP on 8 GPUs
    hidden_size = 4096
    ffn_size = hidden_size * 4
    seq_len, batch = 2048, 2

    mlp = TensorParallelMLP(hidden_size, ffn_size).cuda()
    attn = TensorParallelAttention(hidden_size, num_heads=32).cuda()

    x = torch.randn(batch, seq_len, hidden_size, device='cuda', dtype=torch.bfloat16)

    # Each GPU only has 1/tp_size of the weights
    if rank == 0:
        total_params = sum(p.numel() for p in mlp.parameters()) * world_size
        local_params = sum(p.numel() for p in mlp.parameters())
        print(f"MLP: {total_params/1e6:.1f}M total, {local_params/1e6:.1f}M per GPU")
        print(f"TP size: {world_size}, Sharding: {total_params/local_params:.0f}x")

    # Forward
    x = attn(x)
    x = mlp(x)
    loss = x.sum()
    loss.backward()

    if rank == 0:
        print(f"Rank {rank} | Loss: {loss.item():.3f} | Backward done")

    dist.destroy_process_group()

if __name__ == "__main__":
    main()