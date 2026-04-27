#!/usr/bin/env python3
# 249_paged_attention.py - PagedAttention KV cache manager, vLLM style
# Paper: Efficient Memory Management for Large Language Model Serving with PagedAttention

import torch
import torch.nn.functional as F
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import math

@dataclass
class Block:
    """Physical memory block storing KV for multiple tokens"""
    block_id: int
    ref_count: int = 0 # How many sequences reference this block
    key_cache: Optional[torch.Tensor] = None # [block_size, num_heads, head_dim]
    value_cache: Optional[torch.Tensor] = None
    token_ids: List[int] = None # For debugging, track which tokens are here

    def __post_init__(self):
        if self.token_ids is None:
            self.token_ids = []

class BlockManager:
    """
    Manages physical KV cache blocks. vLLM core component.

    Key ideas:
    1. Physical memory split into fixed-size blocks
    2. Logical sequences map to block tables
    3. Copy-on-write for prefix sharing
    """
    def __init__(
        self,
        num_blocks: int,
        block_size: int,
        num_heads: int,
        head_dim: int,
        dtype: torch.dtype = torch.float16,
        device: str = 'cuda'
    ):
        self.num_blocks = num_blocks
        self.block_size = block_size
        self.num_heads = num_heads
        self.head_dim = head_dim
        self.dtype = dtype
        self.device = device

        # Physical KV cache: pre-allocate all blocks
        self.key_cache = torch.zeros(
            num_blocks, block_size, num_heads, head_dim,
            dtype=dtype, device=device
        )
        self.value_cache = torch.zeros(
            num_blocks, block_size, num_heads, head_dim,
            dtype=dtype, device=device
        )

        # Free block list
        self.free_blocks: List[int] = list(range(num_blocks))
        self.block_tables: Dict[int, List[int]] = {} # seq_id -> [block_id,...]
        self.ref_counts = torch.zeros(num_blocks, dtype=torch.int32, device=device)

    def allocate(self, seq_id: int, num_tokens: int) -> List[int]:
        """Allocate blocks for a new sequence"""
        num_blocks_needed = (num_tokens + self.block_size - 1) // self.block_size
        if len(self.free_blocks) < num_blocks_needed:
            raise RuntimeError(f"OOM: need {num_blocks_needed}, have {len(self.free_blocks)}")

        block_ids = [self.free_blocks.pop() for _ in range(num_blocks_needed)]
        self.block_tables[seq_id] = block_ids
        for bid in block_ids:
            self.ref_counts[bid] += 1
        return block_ids

    def append_slot(self, seq_id: int) -> Tuple[int, int]:
        """Get physical slot for next token. Allocates new block if needed."""
        block_table = self.block_tables[seq_id]
        num_tokens = self._get_num_tokens(seq_id)
        block_idx = num_tokens // self.block_size
        offset = num_tokens % self.block_size

        # Need new block
        if block_idx >= len(block_table):
            if not self.free_blocks:
                raise RuntimeError("OOM: no free blocks")
            new_bid = self.free_blocks.pop()
            block_table.append(new_bid)
            self.ref_counts[new_bid] += 1

        physical_bid = block_table[block_idx]
        return physical_bid, offset

    def free(self, seq_id: int):
        """Free all blocks for a sequence"""
        if seq_id not in self.block_tables:
            return
        for bid in self.block_tables[seq_id]:
            self.ref_counts[bid] -= 1
            if self.ref_counts[bid] == 0:
                self.free_blocks.append(bid)
                # Optional: zero out for security
                # self.key_cache[bid].zero_()
                # self.value_cache[bid].zero_()
        del self.block_tables[seq_id]

    def can_append(self, seq_id: int) -> bool:
        """Check if we can append 1 token without OOM"""
        num_tokens = self._get_num_tokens(seq_id)
        if num_tokens % self.block_size == 0: # Need new block
            return len(self.free_blocks) > 0
        return True

    def fork_seq(self, parent_id: int, child_id: int):
        """Copy-on-write: child shares parent's blocks. For beam search/prefix cache."""
        if parent_id not in self.block_tables:
            raise ValueError(f"Parent {parent_id} not found")
        parent_blocks = self.block_tables[parent_id].copy()
        self.block_tables[child_id] = parent_blocks
        for bid in parent_blocks:
            self.ref_counts[bid] += 1

    def copy_block(self, src_bid: int, dst_bid: int):
        """Copy KV data. Used for CoW when block is modified."""
        self.key_cache[dst_bid].copy_(self.key_cache[src_bid])
        self.value_cache[dst_bid].copy_(self.value_cache[src_bid])

    def _get_num_tokens(self, seq_id: int) -> int:
        """Infer num tokens from block table. Last block may be partial."""
        blocks = self.block_tables.get(seq_id, [])
        if not blocks:
            return 0
        # This is approximate. In real vLLM, track seq_lens separately.
        return (len(blocks) - 1) * self.block_size + 1 # Assume last block has 1 token

    def get_block_table(self, seq_id: int) -> List[int]:
        return self.block_tables.get(seq_id, [])

class PagedAttention:
    """PagedAttention kernel: attention with block-table KV cache"""

    @staticmethod
    def forward(
        query: torch.Tensor, # [num_tokens, num_heads, head_dim]
        key_cache: torch.Tensor, # [num_blocks, block_size, num_heads, head_dim]
        value_cache: torch.Tensor,
        block_tables: torch.Tensor, # [num_seqs, max_blocks]
        context_lens: torch.Tensor, # [num_seqs]
        block_size: int,
        max_seq_len: int,
        num_heads: int,
        head_dim: int,
        scale: float
    ) -> torch.Tensor:
        """
        Compute attention. Each query attends to its own KV via block_table.

        This is a simplified version. Real vLLM uses custom CUDA kernel.
        """
        num_tokens = query.shape[0]
        output = torch.zeros_like(query)

        # For each token, gather its KV and compute attention
        token_idx = 0
        for seq_idx in range(block_tables.shape[0]):
            seq_len = context_lens[seq_idx].item()
            if seq_len == 0:
                continue

            blocks = block_tables[seq_idx][: (seq_len + block_size - 1) // block_size]

            # Gather K, V for this sequence
            keys = []
            values = []
            for bid in blocks:
                keys.append(key_cache[bid])
                values.append(value_cache[bid])
            K = torch.cat(keys, dim=0)[:seq_len] # [seq_len, num_heads, head_dim]
            V = torch.cat(values, dim=0)[:seq_len]

            # Compute attention for all queries in this sequence
            # In batch decode, usually 1 query per seq
            num_q = 1 # Assume 1 token per seq for simplicity
            Q = query[token_idx:token_idx+num_q] # [1, num_heads, head_dim]

            # S = Q @ K.T
            S = torch.einsum('qhd,khd->hqk', Q, K) * scale # [num_heads, 1, seq_len]
            P = F.softmax(S, dim=-1)
            O = torch.einsum('hqk,khd->qhd', P, V) # [1, num_heads, head_dim]

            output[token_idx:token_idx+num_q] = O
            token_idx += num_q

        return output

# Example: Simulating vLLM scheduler + paged attention
class VLLMSimulator:
    def __init__(self, num_blocks=256, block_size=16, num_heads=32, head_dim=128):
        self.block_mgr = BlockManager(
            num_blocks, block_size, num_heads, head_dim,
            dtype=torch.float16, device='cuda' if torch.cuda.is_available() else 'cpu'
        )
        self.seq_id_counter = 0
        self.seq_lens: Dict[int, int] = {}

    def add_request(self, prompt_tokens: int) -> int:
        """New request: allocate blocks and store prompt KV"""
        seq_id = self.seq_id_counter
        self.seq_id_counter += 1
        self.block_mgr.allocate(seq_id, prompt_tokens)
        self.seq_lens[seq_id] = prompt_tokens

        # Simulate filling prompt KV
        for _ in range(prompt_tokens):
            bid, offset = self.block_mgr.append_slot(seq_id)
            self.block_mgr.key_cache[bid, offset] = torch.randn(
                self.block_mgr.num_heads, self.block_mgr.head_dim,
Here's `249_paged_attention.py` - a vLLM-style PagedAttention KV cache manager in Python. This is how vLLM serves LLMs with 24x higher throughput by eliminating KV cache fragmentation.

PagedAttention treats the KV cache like virtual memory: split into fixed-size blocks/pages, allocate on demand, share across sequences.

### **249_paged_attention.py**
```python
#!/usr/bin/env python3
# 249_paged_attention.py - vLLM-style PagedAttention KV cache manager
# Paper: Efficient Memory Management for Large Language Model Serving with PagedAttention

import torch
import torch.nn.functional as F
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import math

@dataclass
class Block:
    """Physical KV cache block - like a 4KB page in OS"""
    block_id: int
    ref_count: int = 0 # For copy-on-write sharing
    seq_ids: set = None

    def __post_init__(self):
        if self.seq_ids is None:
            self.seq_ids = set()

class KVCacheManager:
    """
    Manages paged KV cache like OS virtual memory.

    Key ideas:
    1. Split KV cache into fixed blocks, e.g. 16 tokens per block
    2. Allocate blocks on-demand as sequences grow
    3. Share blocks between sequences for prefix caching / beam search
    4. Non-contiguous: logical sequence = [block_5, block_12, block_3,...]
    """
    def __init__(
        self,
        num_blocks: int,
        block_size: int,
        num_heads: int,
        head_dim: int,
        dtype: torch.dtype = torch.float16,
        device: str = "cuda"
    ):
        self.num_blocks = num_blocks
        self.block_size = block_size
        self.num_heads = num_heads
        self.head_dim = head_dim
        self.dtype = dtype
        self.device = device

        # Physical KV cache: [num_blocks, 2, num_heads, block_size, head_dim]
        # 2 = K and V
        self.kv_cache = torch.empty(
            (num_blocks, 2, num_heads, block_size, head_dim),
            dtype=dtype, device=device
        )

        # Block table: maps logical seq_id -> list of physical block_ids
        self.block_tables: Dict[int, List[int]] = {}

        # Free block pool
        self.free_blocks: List[int] = list(range(num_blocks))
        self.blocks: List[Block] = [Block(i) for i in range(num_blocks)]

        # Per-sequence metadata
        self.seq_lens: Dict[int, int] = {} # seq_id -> current length

    def allocate(self, seq_id: int, num_tokens: int) -> List[int]:
        """Allocate blocks for new tokens. Returns physical block ids."""
        if seq_id not in self.block_tables:
            self.block_tables[seq_id] = []
            self.seq_lens[seq_id] = 0

        curr_len = self.seq_lens[seq_id]
        new_len = curr_len + num_tokens

        # How many blocks do we need total?
        needed_blocks = (new_len + self.block_size - 1) // self.block_size
        curr_blocks = len(self.block_tables[seq_id])

        new_block_ids = []
        for _ in range(needed_blocks - curr_blocks):
            if not self.free_blocks:
                raise RuntimeError("OOM: No free KV cache blocks")
            block_id = self.free_blocks.pop()
            self.blocks[block_id].ref_count += 1
            self.blocks[block_id].seq_ids.add(seq_id)
            self.block_tables[seq_id].append(block_id)
            new_block_ids.append(block_id)

        self.seq_lens[seq_id] = new_len
        return new_block_ids

    def free(self, seq_id: int):
        """Free all blocks for a sequence when it finishes"""
        if seq_id not in self.block_tables:
            return

        for block_id in self.block_tables[seq_id]:
            block = self.blocks[block_id]
            block.ref_count -= 1
            block.seq_ids.discard(seq_id)
            if block.ref_count == 0:
                self.free_blocks.append(block_id)

        del self.block_tables[seq_id]
        del self.seq_lens[seq_id]

    def fork(self, parent_seq_id: int, child_seq_id: int):
        """
        Copy-on-write: child shares parent's blocks initially.
        Used for beam search, parallel sampling. No memory copy yet.
        """
        if parent_seq_id not in self.block_tables:
            raise ValueError(f"Parent seq {parent_seq_id} not found")

        # Share block table - just copy the list of block_ids
        self.block_tables[child_seq_id] = self.block_tables[parent_seq_id].copy()
        self.seq_lens[child_seq_id] = self.seq_lens[parent_seq_id]

        # Increment ref counts
        for block_id in self.block_tables[child_seq_id]:
            self.blocks[block_id].ref_count += 1
            self.blocks[block_id].seq_ids.add(child_seq_id)

    def append_kv(self, seq_id: int, key: torch.Tensor, value: torch.Tensor):
        """
        Append new K,V to sequence. Assumes blocks already allocated.
        key, value: [num_heads, num_new_tokens, head_dim]
        """
        block_table = self.block_tables[seq_id]
        seq_len = self.seq_lens[seq_id]
        num_new_tokens = key.shape[1]

        # Compute position in cache for each new token
        for i in range(num_new_tokens):
            pos = seq_len - num_new_tokens + i
            block_idx = pos // self.block_size
            offset = pos % self.block_size
            physical_block = block_table[block_idx]

            # Copy-on-write: if block is shared, clone it first
            if self.blocks[physical_block].ref_count > 1:
                new_block = self.free_blocks.pop()
                self.kv_cache[new_block].copy_(self.kv_cache[physical_block])

                # Update ref counts
                self.blocks[physical_block].ref_count -= 1
                self.blocks[physical_block].seq_ids.discard(seq_id)
                self.blocks[new_block].ref_count = 1
                self.blocks[new_block].seq_ids = {seq_id}
                block_table[block_idx] = new_block
                physical_block = new_block

            # Write K and V
            self.kv_cache[physical_block, 0, :, offset, :] = key[:, i, :]
            self.kv_cache[physical_block, 1, :, offset, :] = value[:, i, :]

    def get_kv(self, seq_id: int, num_tokens: int) -> Tuple[torch.Tensor, torch.Tensor]:
        """Gather K, V for given sequence. Returns [num_heads, num_tokens, head_dim]"""
        block_table = self.block_tables[seq_id]

        k_list, v_list = [], []
        tokens_left = num_tokens

        for block_id in block_table:
            if tokens_left == 0:
                break
            take = min(tokens_left, self.block_size)
            k_list.append(self.kv_cache[block_id, 0, :, :take, :])
            v_list.append(self.kv_cache[block_id, 1, :, :take, :])
            tokens_left -= take

        K = torch.cat(k_list, dim=1) # [H, N, D]
        V = torch.cat(v_list, dim=1)
        return K, V

def paged_attention(
    query: torch.Tensor, # [num_heads, head_dim]
    kv_cache: KVCacheManager,
    seq_id: int,
    block_table: List[int],
    num_tokens: int,
    sm_scale: float
) -> torch.Tensor:
    """
    PagedAttention kernel: attention with non-contiguous KV cache

    This is what vLLM runs instead of standard attention.
    Processes KV cache block by block to maximize memory bandwidth.
    """
    head_dim = query.shape[-1]
    output = torch.zeros_like(query)
    exp_sum = torch.zeros((), device=query.device, dtype=torch.float32)
    max_logit = torch.full((), -float('inf'), device=query.device, dtype=torch.float32)

    # Stream through KV blocks
    tokens_processed = 0
    for block_id in block_table:
        if tokens_processed >= num_tokens:
            break

        block_tokens = min(kv_cache.block_size, num_tokens - tokens_processed)

        # Load K, V block: [num_heads, block_size, head_dim]
        K_block = kv_cache.kv_cache[block_id, 0, :, :block_tokens, :]
        V_block = kv_cache.kv_cache[block_id, 1, :, :block_tokens, :]

        # Q @ K.T for this block: [num_heads, block_tokens]
        S = torch.einsum('hd,hkd->hk', query, K_block) * sm_scale

        # Online softmax update
        block_max = S.amax(dim=-1, keepdim=True)
        new_max = torch.maximum(max_logit, block_max.squeeze(-1))

        exp_s = torch.exp(S - new_max.unsqueeze(-1))
        exp_sum_new = exp_sum * torch.exp(max_logit - new_max) + exp_s.sum(dim=-1)

        # Update output: O = O_old * exp(m_old - m_new) + exp(S - m_new) @ V
        output = output * torch.exp(max_logit - new_max).unsqueeze(-1)
        output += torch.einsum('hk,hkd->hd', exp_s, V_block)

        max_logit = new_max
        exp_sum = exp_sum_new
        tokens_processed += block_tokens

    output = output / exp_sum.unsqueeze(-1)
    return output

# Example: Simulate vLLM serving
def test_paged_attention():
    batch_size = 4
    seq_len = 1024
    num_heads = 32
    head_dim = 128
    block_size = 16 # 16 tokens per block
    num_blocks = 1000 # Total cache: 1000*16=16K tokens

    cache_mgr = KVCacheManager(
        num_blocks=num_blocks,
        block_size=block_size,
        num_heads=num_heads,
        head_dim=head_dim,
        dtype=torch.float16,
        device='cuda' if torch.cuda.is_available() else 'cpu'
    )

    sm_scale = 1.0 / math.sqrt(head_dim)

    # Simulate 4 requests arriving
    for seq_id in range(batch_size):
        prompt_len = 256 + seq_id * 50
        cache_mgr.allocate(seq_id, prompt_len)

        # Fill with dummy KV from "prefill"
        k = torch.randn(num_heads, prompt_len, head_dim, device=cache_mgr.device, dtype=cache_mgr.dtype)
        v = torch.randn(num_heads, prompt_len, head_dim, device=cache_mgr.device, dtype=cache_mgr.dtype)
        cache_mgr.append_kv(seq_id, k, v)
        print(f"Seq {seq_id}: Allocated {len(cache_mgr.block_tables[seq_id])} blocks for {prompt_len} tokens")

    # Simulate decode: generate 1 token at a time
    for step in range(10):
        for seq_id in range(batch_size):
            # 1. Allocate 1 new block if needed
            cache_mgr.allocate(seq_id, 1)

            # 2. Compute Q for new token
            q = torch.randn(num_heads, head_dim, device=cache_mgr.device, dtype=cache_mgr.dtype)

            # 3. PagedAttention
            out = paged_attention(
                q, cache_mgr, seq_id,
                cache_mgr.block_tables[seq_id],
                cache_mgr.seq_lens[seq_id],
                sm_scale
            )

            # 4. Append new K,V
            new_k = torch.randn(num_heads, 1, head_dim, device=cache_mgr.device, dtype=cache_mgr.dtype)
            new_v = torch.randn(num_heads, 1, head_dim, device=cache_mgr.device, dtype=cache_mgr.dtype)
            cache_mgr.append_kv(seq_id, new_k, new_v)

    # Test copy-on-write: fork seq 0 for beam search
    print("\nForking seq 0 -> seq 4 for beam search...")
    cache_mgr.fork(parent_seq_id=0, child_seq_id=4)
    print(f"Seq 0 blocks: {cache_mgr.block_tables[0]}")
    print(f"Seq 4 blocks: {cache_mgr.block_tables[4]} (shared)")
    print(f"Block 0 ref_count: {cache_mgr.blocks[cache_mgr.block_tables[0][0]].ref_count}")

    # Memory stats
    total_tokens = sum(cache_mgr.seq_lens.values())
    used_blocks = num_blocks - len(cache_mgr.free_blocks)
    waste = used_blocks * block_size - total_tokens
    print(f"\nTotal tokens: {total_tokens}, Used blocks: {used_blocks}/{num_blocks}")
    print(f"Fragmentation waste: {waste} tokens ({waste/(used_blocks*block_size)*100:.1f}%)")

    # Cleanup
    for seq_id in list(cache_mgr.seq_lens.keys()):
        cache_mgr.free(seq_id)
    print(f"After free: {len(cache_mgr.free_blocks)}/{num_blocks} blocks available")

if __name__ == "__main__":
    test_paged_attention()