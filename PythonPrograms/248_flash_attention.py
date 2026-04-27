#!/usr/bin/env python3
# 248_flash_attention.py - FlashAttention-2 from scratch in PyTorch
# Paper: FlashAttention-2: Faster Attention with Better Parallelism and Work Partitioning

import torch
import torch.nn.functional as F
import math
import time
from typing import Optional, Tuple

def flash_attention_2_forward(
    Q: torch.Tensor, # [batch, nheads, seqlen_q, head_dim]
    K: torch.Tensor, # [batch, nheads, seqlen_k, head_dim]
    V: torch.Tensor, # [batch, nheads, seqlen_k, head_dim]
    causal: bool = False,
    sm_scale: Optional[float] = None,
    block_q: int = 64,
    block_k: int = 64
) -> torch.Tensor:
    """
    FlashAttention-2 forward pass. Tiled, online softmax.

    Key idea: Don't materialize Q @ K.T of size [N, N].
    Stream through K,V in blocks, keep running max/sum for softmax.

    Args:
        Q, K, V: query, key, value tensors
        causal: whether to apply causal mask
        sm_scale: 1/sqrt(head_dim), defaults to that
        block_q, block_k: tile sizes. Tune for SRAM size. 64 is safe, 128 faster on A100
    """
    batch_size, n_heads, seq_len_q, head_dim = Q.shape
    _, _, seq_len_k, _ = K.shape

    if sm_scale is None:
        sm_scale = 1.0 / math.sqrt(head_dim)

    # Output and running statistics
    O = torch.zeros_like(Q) # [B, H, Nq, D]
    L = torch.zeros((batch_size, n_heads, seq_len_q), device=Q.device, dtype=torch.float32)
    M = torch.full((batch_size, n_heads, seq_len_q), -float('inf'), device=Q.device, dtype=torch.float32)

    # Tile Q: process Br rows at a time
    num_q_blocks = (seq_len_q + block_q - 1) // block_q
    num_k_blocks = (seq_len_k + block_k - 1) // block_k

    for q_block_idx in range(num_q_blocks):
        q_start = q_block_idx * block_q
        q_end = min(q_start + block_q, seq_len_q)

        # Load Q block into "SRAM": [B, H, Br, D]
        Q_block = Q[:, :, q_start:q_end, :] # [B, H, Br, D]

        # Initialize block accumulators
        O_block = torch.zeros((batch_size, n_heads, q_end - q_start, head_dim),
                              device=Q.device, dtype=Q.dtype)
        l_block = torch.zeros((batch_size, n_heads, q_end - q_start),
                              device=Q.device, dtype=torch.float32)
        m_block = torch.full((batch_size, n_heads, q_end - q_start),
                             -float('inf'), device=Q.device, dtype=torch.float32)

        # Inner loop: stream K, V blocks
        for k_block_idx in range(num_k_blocks):
            k_start = k_block_idx * block_k
            k_end = min(k_start + block_k, seq_len_k)

            # Load K, V blocks: [B, H, Bc, D]
            K_block = K[:, :, k_start:k_end, :]
            V_block = V[:, :, k_start:k_end, :]

            # Compute S = Q @ K.T * scale: [B, H, Br, Bc]
            S_block = torch.einsum('bhqd,bhkd->bhqk', Q_block, K_block) * sm_scale

            # Causal mask
            if causal:
                # q_pos = q_start + i, k_pos = k_start + j
                # Mask if k_pos > q_pos
                q_pos = torch.arange(q_start, q_end, device=Q.device).view(-1, 1)
                k_pos = torch.arange(k_start, k_end, device=Q.device).view(1, -1)
                causal_mask = k_pos > q_pos # [Br, Bc]
                S_block.masked_fill_(causal_mask.unsqueeze(0).unsqueeze(0), -float('inf'))

            # Online softmax: update m, l, O without storing full S
            # m_new = max(m_old, rowmax(S))
            m_new = torch.maximum(m_block, S_block.amax(dim=-1)) # [B, H, Br]

            # P = exp(S - m_new) for numerical stability
            P_block = torch.exp(S_block - m_new.unsqueeze(-1)) # [B, H, Br, Bc]

            # l_new = exp(m_old - m_new) * l_old + sum(P)
            alpha = torch.exp(m_block - m_new) # [B, H, Br]
            l_block = alpha * l_block + P_block.sum(dim=-1) # [B, H, Br]

            # O_new = diag(exp(m_old - m_new)) @ O_old + P @ V
            O_block = alpha.unsqueeze(-1) * O_block + torch.einsum('bhqk,bhkd->bhqd', P_block, V_block)

            m_block = m_new

        # Write block results to output
        O[:, :, q_start:q_end, :] = O_block / l_block.unsqueeze(-1)
        L[:, :, q_start:q_end] = m_block + torch.log(l_block)
        M[:, :, q_start:q_end] = m_block

    return O

def standard_attention(Q, K, V, causal=False, sm_scale=None):
    """Reference implementation: standard O(N^2) attention"""
    if sm_scale is None:
        sm_scale = 1.0 / math.sqrt(Q.shape[-1])

    S = torch.einsum('bhqd,bhkd->bhqk', Q, K) * sm_scale
    if causal:
        mask = torch.triu(torch.ones(S.shape[-2:], device=S.device, dtype=torch.bool), diagonal=1)
        S.masked_fill_(mask, -float('inf'))

    P = F.softmax(S, dim=-1)
    O = torch.einsum('bhqk,bhkd->bhqd', P, V)
    return O

def benchmark():
    torch.manual_seed(0)
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    dtype = torch.float16 if device == 'cuda' else torch.float32

    configs = [
        (1, 16, 2048, 64), # B, H, N, D
        (1, 16, 4096, 64),
        (1, 16, 8192, 64),
    ]

    for B, H, N, D in configs:
        Q = torch.randn(B, H, N, D, device=device, dtype=dtype)
        K = torch.randn(B, H, N, D, device=device, dtype=dtype)
        V = torch.randn(B, H, N, D, device=device, dtype=dtype)

        # Warmup
        for _ in range(3):
            _ = flash_attention_2_forward(Q, K, V, causal=True)
            _ = standard_attention(Q, K, V, causal=True)

        if device == 'cuda': torch.cuda.synchronize()
        t0 = time.time()
        for _ in range(10):
            O_flash = flash_attention_2_forward(Q, K, V, causal=True, block_q=64, block_k=64)
        if device == 'cuda': torch.cuda.synchronize()
        flash_time = (time.time() - t0) / 10

        if device == 'cuda': torch.cuda.synchronize()
        t0 = time.time()
        for _ in range(10):
            O_ref = standard_attention(Q, K, V, causal=True)
        if device == 'cuda': torch.cuda.synchronize()
        ref_time = (time.time() - t0) / 10

        # Correctness
        max_diff = (O_flash - O_ref).abs().max().item()
        speedup = ref_time / flash_time

        print(f"N={N} | Flash: {flash_time*1000:.2f}ms | Std: {ref_time*1000:.2f}ms | "
              f"Speedup: {speedup:.2f}x | Max diff: {max_diff:.2e}")

        # Memory: standard needs N^2, flash needs N*block_size
        mem_std = B * H * N * N * 2 / 1024**2 # FP16
        mem_flash = B * H * N * 64 * 2 / 1024**2
        print(f" Mem: Std {mem_std:.1f}MB vs Flash {mem_flash:.1f}MB")

if __name__ == "__main__":
    benchmark()

