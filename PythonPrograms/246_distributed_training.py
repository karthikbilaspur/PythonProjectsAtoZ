#!/usr/bin/env python3
# 246_distributed_training.py - Ring-AllReduce from scratch with NCCL backend
# Run: torchrun --nproc_per_node=4 246_distributed_training.py

import os
import torch
import torch.distributed as dist
import torch.multiprocessing as mp
from typing import List

class RingAllReduce:
    """
    Manual Ring-AllReduce implementation using NCCL P2P primitives.
    This mimics what NCCL does internally for allreduce.
    """

    def __init__(self, rank: int, world_size: int, device: torch.device):
        self.rank = rank
        self.world_size = world_size
        self.device = device
        self.next_rank = (rank + 1) % world_size
        self.prev_rank = (rank - 1 + world_size) % world_size

    def _ring_reduce_scatter(self, tensor: torch.Tensor) -> torch.Tensor:
        """
        Step 1 of Ring-AllReduce: Reduce-Scatter
        Each rank ends up with 1/N of the final sum
        """
        chunk_size = tensor.numel() // self.world_size
        remainder = tensor.numel() % self.world_size

        # Split tensor into chunks
        chunks = []
        offset = 0
        for i in range(self.world_size):
            size = chunk_size + (1 if i < remainder else 0)
            chunks.append(tensor.flatten()[offset:offset+size])
            offset += size

        # Output buffer for my chunk
        output_chunk = chunks[self.rank].clone()
        recv_buffer = torch.empty_like(output_chunk)

        # Ring reduce-scatter: N-1 steps
        for step in range(self.world_size - 1):
            send_chunk_idx = (self.rank - step) % self.world_size
            recv_chunk_idx = (self.rank - step - 1) % self.world_size

            send_tensor = chunks[send_chunk_idx]

            # NCCL P2P: send to next, recv from prev
            send_op = dist.isend(send_tensor, self.next_rank)
            recv_op = dist.irecv(recv_buffer, self.prev_rank)

            send_op.wait()
            recv_op.wait()

            # Accumulate into my chunk if I'm responsible for it
            if recv_chunk_idx == self.rank:
                output_chunk += recv_buffer
            else:
                chunks[recv_chunk_idx] = recv_buffer.clone()

        return output_chunk

    def _ring_allgather(self, my_chunk: torch.Tensor, total_size: int) -> torch.Tensor:
        """
        Step 2 of Ring-AllReduce: All-Gather
        Broadcast each chunk so all ranks have full result
        """
        chunk_size = my_chunk.numel()
        output = torch.empty(total_size, deviceHere's `246_distributed_training.py` - a from-scratch Ring-AllReduce implementation in Python. This shows how NCCL works under the hood using raw sockets + CUDA. For real training you'd just use `torch.distributed`, but this is for understanding the algorithm.

### **246_distributed_training.py**
```python
#!/usr/bin/env python3
# 246_distributed_training.py - Ring-AllReduce from scratch
# Emulates NCCL Ring-AllReduce using Python + CUDA + sockets
# Usage: torchrun --nproc_per_node=4 246_distributed_training.py

import os
import sys
import socket
import pickle
import argparse
import time
from typing import List
import numpy as np

try:
    import torch
    import torch.distributed as dist
    HAS_TORCH = True
except ImportError:
    HAS_TORCH = False
    print("Warning: PyTorch not found. Using numpy fallback for CPU demo.")

class RingAllReduce:
    """
    Ring-AllReduce implementation from scratch.

    Algorithm: 2 phases, N-1 steps each for N ranks
    1. Scatter-Reduce: each rank sends/recvs 1/N chunk, reduces locally
    2. All-Gather: broadcast reduced chunks around ring

    Total data sent per rank: 2*(N-1)/N * size. Bandwidth optimal.
    """

    def __init__(self, rank: int, world_size: int, master_addr: str, master_port: int):
        self.rank = rank
        self.world_size = world_size
        self.master_addr = master_addr
        self.master_port = master_port

        self.next_rank = (rank + 1) % world_size
        self.prev_rank = (rank - 1 + world_size) % world_size

        # Setup sockets for ring communication
        self.send_sock = None
        self.recv_sock = None
        self._setup_ring()

        self.device = "cuda" if HAS_TORCH and torch.cuda.is_available() else "cpu"
        if HAS_TORCH and self.device == "cuda":
            torch.cuda.set_device(rank % torch.cuda.device_count())
            print(f"Rank {rank}: Using GPU {torch.cuda.current_device()}")

    def _setup_ring(self):
        """Create TCP ring: rank i connects to i+1, accepts from i-1"""
        # Server socket to accept from prev_rank
        self.recv_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.recv_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.recv_sock.bind(('0.0.0.0', self.master_port + self.rank))
        self.recv_sock.listen(1)

        # Barrier: wait for all ranks to start listening
        self._barrier_tcp()

        # Client socket to connect to next_rank
        self.send_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        target_port = self.master_port + self.next_rank
        target_addr = self.master_addr if self.next_rank!= 0 else '127.0.0.1'

        for attempt in range(30):
            try:
                self.send_sock.connect((target_addr, target_port))
                break
            except ConnectionRefusedError:
                time.sleep(0.1)
        else:
            raise RuntimeError(f"Rank {self.rank} failed to connect to {self.next_rank}")

        # Accept connection from prev_rank
        self.recv_conn, _ = self.recv_sock.accept()
        print(f"Rank {self.rank}: Ring connected {self.prev_rank} -> {self.rank} -> {self.next_rank}")

    def _barrier_tcp(self):
        """Simple TCP barrier using master"""
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if self.rank == 0:
            # Master: listen for all ranks
            srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind(('0.0.0.0', self.master_port))
            srv.listen(self.world_size)
            conns = [srv.accept()[0] for _ in range(self.world_size)]
            for c in conns: c.send(b'GO')
            for c in conns: c.close()
            srv.close()
        else:
            time.sleep(0.1 * self.rank)
            for attempt in range(50):
                try:
                    sock.connect((self.master_addr, self.master_port))
                    sock.recv(2)
                    sock.close()
                    break
                except:
                    time.sleep(0.1)

    def _send(self, tensor):
        """Send tensor to next rank in ring"""
        if HAS_TORCH and isinstance(tensor, torch.Tensor):
            data = tensor.cpu().numpy()
        else:
            data = np.array(tensor)

        payload = pickle.dumps((data.shape, data.dtype, data.tobytes()))
        size = len(payload).to_bytes(8, 'big')
        self.send_sock.sendall(size + payload)

    def _recv(self):
        """Receive tensor from prev rank in ring"""
        size = int.from_bytes(self._recv_exact(8), 'big')
        payload = self._recv_exact(size)
        shape, dtype, data = pickle.loads(payload)
        arr = np.frombuffer(data, dtype=dtype).reshape(shape)
        if HAS_TORCH:
            return torch.from_numpy(arr).to(self.device)
        return arr

    def _recv_exact(self, n):
        buf = b''
        while len(buf) < n:
            chunk = self.recv_conn.recv(n - len(buf))
            if not chunk: raise ConnectionError("Socket closed")
            buf += chunk
        return buf

    def allreduce(self, tensor):
        """
        Ring-AllReduce main algorithm
        Args: tensor - local data to reduce. In-place modified.
        """
        if self.world_size == 1:
            return tensor

        # Split tensor into N chunks
        if HAS_TORCH and isinstance(tensor, torch.Tensor):
            flat = tensor.view(-1)
            chunk_size = (flat.numel() + self.world_size - 1) // self.world_size
            chunks = [flat[i*chunk_size:min((i+1)*chunk_size, flat.numel())]
                      for i in range(self.world_size)]
        else:
            flat = tensor.flatten()
            chunk_size = (flat.size + self.world_size - 1) // self.world_size
            chunks = [flat[i*chunk_size:min((i+1)*chunk_size, flat.size)]
                      for i in range(self.world_size)]

        # Phase 1: Scatter-Reduce. N-1 steps
        send_idx = self.rank
        recv_idx = (self.rank - 1 + self.world_size) % self.world_size

        for step in range(self.world_size - 1):
            self._send(chunks[send_idx])
            received = self._recv()

            # Reduce: sum with local chunk
            chunks[recv_idx] = chunks[recv_idx] + received

            send_idx = (send_idx - 1 + self.world_size) % self.world_size
            recv_idx = (recv_idx - 1 + self.world_size) % self.world_size

        # Phase 2: All-Gather. N-1 steps
        send_idx = (self.rank + 1) % self.world_size
        recv_idx = self.rank

        for step in range(self.world_size - 1):
            self._send(chunks[send_idx])
            chunks[recv_idx] = self._recv()

            send_idx = (send_idx - 1 + self.world_size) % self.world_size
            recv_idx = (recv_idx - 1 + self.world_size) % self.world_size

        return tensor

    def close(self):
        if self.send_sock: self.send_sock.close()
        if self.recv_conn: self.recv_conn.close()
        if self.recv_sock: self.recv_sock.close()

def benchmark_nccl_vs_ring():
    """Compare our Ring-AllReduce vs NCCL"""
    if not HAS_TORCH or not dist.is_initialized():
        print("Skipping NCCL benchmark: torch.distributed not initialized")
        return

    rank = dist.get_rank()
    world_size = dist.get_world_size()
    device = f"cuda:{rank % torch.cuda.device_count()}"

    sizes = [1024, 1024**2, 16*1024**2] # 4KB, 4MB, 64MB

    for numel in sizes:
        x = torch.randn(numel, device=device)

        # Warmup
        for _ in range(5):
            dist.all_reduce(x.clone())

        # NCCL benchmark
        torch.cuda.synchronize()
        t0 = time.time()
        for _ in range(20):
            dist.all_reduce(x.clone())
        torch.cuda.synchronize()
        nccl_time = (time.time() - t0) / 20

        size_mb = numel * 4 / 1024**2
        nccl_bw = 2 * (world_size - 1) / world_size * size_mb / nccl_time / 1000

        if rank == 0:
            print(f"Size: {size_mb:.1f}MB | NCCL: {nccl_time*1000:.2f}ms | BW: {nccl_bw:.2f} GB/s")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--master_addr", default="127.0.0.1")
    parser.add_argument("--master_port", type=int, default=29500)
    parser.add_argument("--backend", default="nccl", choices=["nccl", "ring"])
    args = parser.parse_args()

    # Get rank/world_size from torchrun env or default to 1
    rank = int(os.environ.get("RANK", 0))
    world_size = int(os.environ.get("WORLD_SIZE", 1))

    if args.backend == "nccl" and HAS_TORCH:
        # Use real NCCL
        dist.init_process_group("nccl", init_method=f"tcp://{args.master_addr}:{args.master_port}",
                                rank=rank, world_size=world_size)
        print(f"Rank {rank}/{world_size}: NCCL initialized")
        benchmark_nccl_vs_ring()
        dist.destroy_process_group()
    else:
        # Use our Ring-AllReduce
        ring = RingAllReduce(rank, world_size, args.master_addr, args.master_port)

        # Test correctness
        if HAS_TORCH:
            x = torch.ones(1024, device=ring.device) * (rank + 1)
        else:
            x = np.ones(1024) * (rank + 1)

        print(f"Rank {rank} before: sum={x.sum().item():.1f}")
        ring.allreduce(x)
        expected = sum(range(1, world_size + 1)) * 1024
        actual = x.sum().item()
        print(f"Rank {rank} after: sum={actual:.1f}, expected={expected:.1f}")
        assert abs(actual - expected) < 1e-3, "AllReduce failed!"

        # Benchmark
        if HAS_TORCH:
            for size in [1024, 1024**2, 16*1024**2]:
                x = torch.randn(size, device=ring.device)
                if ring.device == "cuda": torch.cuda.synchronize()
                t0 = time.time()
                for _ in range(10):
                    ring.allreduce(x.clone())
                if ring.device == "cuda": torch.cuda.synchronize()
                dt = (time.time() - t0) / 10
                size_mb = size * 4 / 1024**2
                bw = 2 * (world_size - 1) / world_size * size_mb / dt / 1000
                if rank == 0:
                    print(f"Size: {size_mb:.1f}MB | Ring: {dt*1000:.2f}ms | BW: {bw:.2f} GB/s")

        ring.close()

if __name__ == "__main__":
    main()