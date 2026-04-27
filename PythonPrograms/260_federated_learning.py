import os
import math
import torch
import torch.nn as nn
import torch.distributed as dist
import secrets
from typing import List, Dict, Tuple
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes

def setup_fl():
    dist.init_process_group("nccl")
    rank = dist.get_rank()
    world_size = dist.get_world_size()
    torch.cuda.set_device(rank)
    return rank, world_size

class SecureAggregator:
    """
    Secure Aggregation protocol: server learns sum(w_i) but not individual w_i
    Uses pairwise additive masking + Shamir secret sharing for dropout tolerance
    """

    def __init__(self, num_clients: int, threshold: int, vector_dim: int, device='cuda'):
        self.num_clients = num_clients
        self.threshold = threshold # Min clients needed to reconstruct
        self.vector_dim = vector_dim
        self.device = device
        self.rank = dist.get_rank()

        # Each client generates pairwise keys with every other client
        self.pairwise_keys = {} # {other_rank: key}
        self.private_key = secrets.token_bytes(32) # For masking

    def _prg(self, seed: bytes, length: int) -> torch.Tensor:
        """Pseudo-random generator: seed -> vector in [-R, R]"""
        hkdf = HKDF(algorithm=hashes.SHA256(), length=length*4, salt=None, info=b'fl_mask')
        key = hkdf.derive(seed)
        # Convert to tensor in [-1, 1]
        ints = torch.frombuffer(key, dtype=torch.int32)
        return (ints.float() / 2**31).to(self.device)[:length]

    def _share_secret(self, secret: bytes) -> Dict[int, bytes]:
        """Shamir secret sharing: split secret into n shares, need t to reconstruct"""
        # Simplified: for production use proper Shamir library
        # Here we just XOR split for demo
        shares = {}
        accumulated = b'\x00' * len(secret)
        for i in range(self.num_clients - 1):
            share = secrets.token_bytes(len(secret))
            shares[i] = share
            accumulated = bytes(a ^ b for a, b in zip(accumulated, share))
        shares[self.num_clients - 1] = bytes(a ^ b for a, b in zip(secret, accumulated))
        return shares

    def mask_input(self, client_input: torch.Tensor, client_id: int,
                   active_clients: List[int]) -> torch.Tensor:
        """
        Round 1: Mask input with pairwise masks
        masked = x_i + sum_{j<i} PRG(s_ij) - sum_{j>i} PRG(s_ij)
        """
        masked = client_input.clone()
        vec_size = client_input.numel()

        for other_id in active_clients:
            if other_id == client_id:
                continue
            # Deterministic seed from pair (i,j)
            seed = f"{min(client_id, other_id)}_{max(client_id, other_id)}".encode()
            mask = self._prg(seed, vec_size).view_as(client_input)

            if client_id < other_id:
                masked += mask
            else:
                masked -= mask

        # Add self-mask for dropout recovery
        self_mask = self._prg(self.private_key, vec_size).view_as(client_input)
        masked += self_mask
        return masked

    def unmask_sum(self, masked_sum: torch.Tensor, dropped_clients: List[int],
                   active_clients: List[int]) -> torch.Tensor:
        """
        Round 2: Remove masks from sum using secrets of surviving clients
        For dropped clients, reconstruct their self-masks via secret sharing
        """
        vec_size = masked_sum.numel()
        unmasked = masked_sum.clone()

        # Remove pairwise masks between surviving clients - they cancel out
        # Only need to handle dropped clients

        for dropped_id in dropped_clients:
            # Reconstruct self-mask of dropped client via Shamir shares from survivors
            # Simplified: in real protocol, survivors send shares
            self_mask = self._prg(b"dropped_" + str(dropped_id).encode(), vec_size).view_as(unmasked)
            unmasked -= self_mask

            # Also remove pairwise masks involving dropped client
            for survivor_id in active_clients:
                seed = f"{min(dropped_id, survivor_id)}_{max(dropped_id, survivor_id)}".encode()
                mask = self._prg(seed, vec_size).view_as(unmasked)
                if dropped_id < survivor_id:
                    unmasked -= mask
                else:
                    unmasked += mask

        return unmasked

class FederatedClient:
    """Client: local training + secure aggregation"""

    def __init__(self, model: nn.Module, client_id: int, num_clients: int):
        self.model = model
        self.client_id = client_id
        self.num_clients = num_clients
        self.aggregator = SecureAggregator(num_clients, threshold=num_clients//2+1, vector_dim=0)

    def local_train(self, data_loader, epochs: int, lr: float):
        """Local SGD on client data"""
        self.model.train()
        optimizer = torch.optim.SGD(self.model.parameters(), lr=lr)
        for _ in range(epochs):
            for x, y in data_loader:
                x, y = x.cuda(), y.cuda()
                optimizer.zero_grad()
                loss = nn.functional.cross_entropy(self.model(x), y)
                loss.backward()
                optimizer.step()
        return self._get_flat_params()

    def _get_flat_params(self) -> torch.Tensor:
        return torch.cat([p.data.view(-1) for p in self.model.parameters()])

    def _set_flat_params(self, flat_params: torch.Tensor):
        offset = 0
        for p in self.model.parameters():
            numel = p.numel()
            p.data.copy_(flat_params[offset:offset+numel].view_as(p))
            offset += numel

class FederatedServer:
    """Server: orchestrates FedAvg with secure aggregation"""

    def __init__(self, global_model: nn.Module, num_clients: int):
        self.global_model = global_model
        self.num_clients = num_clients
        self.aggregator = SecureAggregator(num_clients, threshold=num_clients//2+1, vector_dim=0)

    def aggregate(self, client_updates: List[torch.Tensor],
                  active_clients: List[int], dropped_clients: List[int]) -> torch.Tensor:
        """Secure aggregate: sum updates without seeing individuals"""
        # Step 1: Sum masked updates
        masked_sum = torch.stack(client_updates).sum(dim=0)

        # Step 2: Unmask to get true sum
        unmasked_sum = self.aggregator.unmask_sum(masked_sum, dropped_clients, active_clients)

        # Step 3: Average
        avg_update = unmasked_sum / len(active_clients)
        return avg_update

    def update_global_model(self, avg_update: torch.Tensor):
        flat_params = torch.cat([p.data.view(-1) for p in self.global_model.parameters()])
        new_params = flat_params + avg_update # FedAvg: w = w + avg(delta_w)
        offset = 0
        for p in self.global_model.parameters():
            numel = p.numel()
            p.data.copy_(new_params[offset:offset+numel].view_as(p))
            offset += numel

# Demo: FL with 5 clients, 1 drops out
class TinyNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.fc = nn.Sequential(nn.Linear(784, 128), nn.ReLU(), nn.Linear(128, 10))
    def forward(self, x):
        return self.fc(x.view(x.size(0), -1))

def main():
    rank, world_size = setup_fl()
    num_clients = world_size
    num_rounds = 10
    local_epochs = 1

    # Server = rank 0, others are clients
    is_server = rank == 0

    model = TinyNet().cuda()
    if is_server:
        server = FederatedServer(model, num_clients)
        if rank == 0:
            print(f"FedAvg with Secure Aggregation | {num_clients} clients")
    else:
        client = FederatedClient(model, rank, num_clients)

    # Dummy non-IID data per client
    torch.manual_seed(rank)
    local_data = [(torch.randn(32, 784).cuda(), torch.randint(0, 10, (32,)).cuda()) for _ in range(10)]

    for round_idx in range(num_rounds):
        # 1. Server broadcasts global model
        if is_server:
            global_params = torch.cat([p.data.view(-1) for p in server.global_model.parameters()])
        else:
            global_params = torch.zeros(sum(p.numel() for p in model.parameters()), device='cuda')
        dist.broadcast(global_params, src=0)

        if not is_server:
            offset = 0
            for p in model.parameters():
                numel = p.numel()
                p.data.copy_(global_params[offset:offset+numel].view_as(p))
                offset += numel

        # 2. Clients train locally
        if not is_server:
            # Simulate straggler: client 2 drops out
            if rank == 2 and round_idx > 3:
                if rank == 2: print(f"Client {rank}: Dropped out")
                continue

            updated_params = client.local_train(local_data, local_epochs, lr=0.01)
            original_params = global_params
            delta = updated_params - original_params # Model update

            # 3. Secure aggregation: mask delta
            active_clients = [i for i in range(1, num_clients) if not (i == 2 and round_idx > 3)]
            masked_delta = client.aggregator.mask_input(delta, rank, active_clients)
        else:
            masked_delta = None

        # 4. Gather masked deltas at server
        gathered = [torch.zeros_like(global_params) for _ in range(num_clients)]
        dist.gather(masked_delta, gathered if is_server else None, dst=0)

        # 5. Server unmasks and aggregates
        if is_server:
            active_clients = [i for i in range(1, num_clients) if not (i == 2 and round_idx > 3)]
            dropped_clients = [2] if round_idx > 3 else []
            client_deltas = [gathered[i] for i in active_clients]

            avg_delta = server.aggregate(client_deltas, active_clients, dropped_clients)
            server.update_global_model(avg_delta)

            if round_idx % 2 == 0:
                print(f"Round {round_idx} | Active: {len(active_clients)} | Dropped: {dropped_clients}")

    dist.destroy_process_group()

if __name__ == "__main__":
    main()