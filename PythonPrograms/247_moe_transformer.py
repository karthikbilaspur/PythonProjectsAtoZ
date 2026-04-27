#!/usr/bin/env python3
# 247_moe_transformer.py - Mixture-of-Experts layer for transformers
# Paper: Switch Transformers, GShard, Mixtral-8x7B

import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Tuple, Optional

class Expert(nn.Module):
    """Single MLP expert: 2-layer FFN with SwiGLU"""
    def __init__(self, d_model: int, d_ff: int, dropout: float = 0.1):
        super().__init__()
        self.w1 = nn.Linear(d_model, d_ff, bias=False)
        self.w2 = nn.Linear(d_ff, d_model, bias=False)
        self.w3 = nn.Linear(d_model, d_ff, bias=False) # SwiGLU gate
        self.dropout = nn.Dropout(dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # SwiGLU: Swish(xW1) * (xW3) @ W2
        return self.dropout(self.w2(F.silu(self.w1(x)) * self.w3(x)))

class MoELayer(nn.Module):
    """
    Mixture-of-Experts layer with top-k routing

    Args:
        d_model: Model dimension
        num_experts: Total number of experts
        top_k: How many experts to route each token to. k=1 is Switch, k=2 is GShard/Mixtral
        d_ff: Expert hidden dim. Usually 4*d_model
        capacity_factor: Over-provision tokens per expert. 1.0 = perfect balance
        drop_tokens: Drop tokens if expert exceeds capacity
    """
    def __init__(
        self,
        d_model: int,
        num_experts: int = 8,
        top_k: int = 2,
        d_ff: Optional[int] = None,
        capacity_factor: float = 1.25,
        drop_tokens: bool = True,
        aux_loss_weight: float = 0.01
    ):
        super().__init__()
        self.d_model = d_model
        self.num_experts = num_experts
        self.top_k = top_k
        self.d_ff = d_ff or 4 * d_model
        self.capacity_factor = capacity_factor
        self.drop_tokens = drop_tokens
        self.aux_loss_weight = aux_loss_weight

        # Router: linear layer producing logits for each expert
        self.gate = nn.Linear(d_model, num_experts, bias=False)

        # Experts
        self.experts = nn.ModuleList([
            Expert(d_model, self.d_ff) for _ in range(num_experts)
        ])

        self.aux_loss = 0.0

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Args:
            x: [batch, seq_len, d_model]
        Returns:
            output: [batch, seq_len, d_model]
        """
        batch_size, seq_len, d_model = x.shape
        num_tokens = batch_size * seq_len
        x_flat = x.view(num_tokens, d_model) # [num_tokens, d_model]

        # 1. Router: compute logits and softmax scores
        logits = self.gate(x_flat) # [num_tokens, num_experts]
        probs = F.softmax(logits, dim=-1) # [num_tokens, num_experts]

        # 2. Top-k selection
        top_k_probs, top_k_indices = torch.topk(probs, self.top_k, dim=-1)
        # top_k_probs: [num_tokens, top_k], top_k_indices: [num_tokens, top_k]

        # Normalize top-k probs so they sum to 1
        top_k_probs = top_k_probs / top_k_probs.sum(dim=-1, keepdim=True)

        # 3. Compute capacity: max tokens per expert
        tokens_per_expert = num_tokens / self.num_experts
        capacity = int(tokens_per_expert * self.capacity_factor)
        capacity = max(capacity, 4) # Min capacity

        # 4. Create dispatch and combine tensors
        # dispatch_mask[i, j, e] = 1 if token i, choice j goes to expert e
        dispatch_mask = torch.zeros(
            num_tokens, self.top_k, self.num_experts,
            device=x.device, dtype=torch.bool
        )
        dispatch_mask.scatter_(2, top_k_indices.unsqueeze(-1), True)

        # Track expert load for aux loss
        expert_counts = dispatch_mask.sum(dim=(0, 1)) # [num_experts]
        load = expert_counts.float() / (num_tokens * self.top_k)
        importance = probs.sum(dim=0) / num_tokens # [num_experts]

        # Aux loss: encourages uniform routing. From Switch Transformer
        self.aux_loss = self.aux_loss_weight * self.num_experts * (load * importance).sum()

        # 5. Dispatch tokens to experts
        expert_inputs = []
        expert_outputs = []
        combine_weights = torch.zeros(num_tokens, self.num_experts, device=x.device)

        for e in range(self.num_experts):
            # Find which tokens go to expert e
            # token_idx: which tokens, k_idx: which of the top-k choices
            token_idx, k_idx = torch.where(dispatch_mask[:, :, e])

            if token_idx.numel() == 0:
                expert_outputs.append(None)
                continue

            # Handle capacity: drop tokens if too many
            if self.drop_tokens and token_idx.numel() > capacity:
                perm = torch.randperm(token_idx.numel(), device=x.device)
                token_idx = token_idx[perm[:capacity]]
                k_idx = k_idx[perm[:capacity]]

            # Gather inputs for this expert
            expert_input = x_flat[token_idx] # [num_assigned, d_model]
            expert_inputs.append(expert_input)

            # Run expert
            expert_output = self.experts[e](expert_input) # [num_assigned, d_model]

            # Store combine weights
            weights = top_k_probs[token_idx, k_idx]
            combine_weights[token_idx, e] = weights

            expert_outputs.append((token_idx, expert_output))

        # 6. Combine expert outputs
        output_flat = torch.zeros_like(x_flat)
        for e, result in enumerate(expert_outputs):
            if result is None:
                continue
            token_idx, expert_output = result
            weights = combine_weights[token_idx, e].unsqueeze(-1)
            output_flat[token_idx] += weights * expert_output

        return output_flat.view(batch_size, seq_len, d_model)

class MoETransformerBlock(nn.Module):
    """Standard transformer block but with MoE instead of FFN"""
    def __init__(self, d_model: int, n_heads: int, num_experts: int = 8, top_k: int = 2):
        super().__init__()
        self.attn = nn.MultiheadAttention(d_model, n_heads, batch_first=True)
        self.norm1 = nn.LayerNorm(d_model)
        self.norm2 = nn.LayerNorm(d_model)
        self.moe = MoELayer(d_model, num_experts=num_experts, top_k=top_k)

    def forward(self, x: torch.Tensor, attn_mask: Optional[torch.Tensor] = None):
        # Self-attention
        attn_out, _ = self.attn(x, x, x, attn_mask=attn_mask)
        x = self.norm1(x + attn_out)

        # MoE FFN
        moe_out = self.moe(x)
        x = self.norm2(x + moe_out)
        return x

def get_aux_loss(model: nn.Module) -> torch.Tensor:
    """Collect aux load-balancing loss from all MoE layers"""
    aux_loss = 0.0
    for module in model.modules():
        if isinstance(module, MoELayer):
            aux_loss += module.aux_loss
            module.aux_loss = 0.0 # Reset
    return aux_loss

# Example usage
def test_moe():
    batch, seq_len, d_model = 4, 128, 512
    num_experts, top_k = 8, 2

    model = MoETransformerBlock(d_model, n_heads=8, num_experts=num_experts, top_k=top_k)
    x = torch.randn(batch, seq_len, d_model)

    # Forward
    out = model(x)
    print(f"Input: {x.shape}, Output: {out.shape}")

    # Aux loss for load balancing
    aux_loss = get_aux_loss(model)
    print(f"Aux load balancing loss: {aux_loss.item():.6f}")

    # Check expert utilization
    moe = model.moe
    logits = moe.gate(x.view(-1, d_model))
    expert_counts = torch.topk(logits, top_k, dim=-1)[1].flatten().bincount(minlength=num_experts)
    print(f"Tokens per expert: {expert_counts.tolist()}")
    print(f"Utilization: {expert_counts.float() / expert_counts.sum() * 100}")

if __name__ == "__main__":
    test_moe()