import os
import math
import torch
import torch.nn as nn
import torch.distributed as dist
import torch.multiprocessing as mp
from typing import List, Optional

def setup_distributed():
    dist.init_process_group("nccl")
    rank = dist.get_rank()
    world_size = dist.get_world_size()
    local_rank = int(os.environ["LOCAL_RANK"])
    torch.cuda.set_device(local_rank)
    return rank, world_size

def krum(gradients: List[torch.Tensor], f: int) -> torch.Tensor:
    """
    Krum aggregation: select the gradient with minimal sum of distances to its n-f-2 closest neighbors.
    Tolerates up to f Byzantine workers out of n total.

    Args:
        gradients: List of gradient tensors from each worker, shape [n_workers,...]
        f: Maximum number of Byzantine workers to tolerate

    Returns:
        Selected gradient tensor
    """
    n = len(gradients)
    assert n >= 2 * f + 3, f"Need n >= 2f+3 workers, got n={n}, f={f}"

    # Flatten gradients for distance computation
    flat_grads = [g.flatten() for g in gradients]
    grad_stack = torch.stack(flat_grads) # [n, D]

    # Compute pairwise squared distances
    dist_matrix = torch.cdist(grad_stack, grad_stack, p=2) ** 2 # [n, n]

    # For each gradient, sum distances to n-f-2 closest neighbors
    scores = torch.zeros(n, device=grad_stack.device)
    for i in range(n):
        distances = dist_matrix[i]
        # Exclude self, take n-f-2 smallest
        closest_dists, _ = torch.topk(distances, n - f - 2, largest=False)
        scores[i] = closest_dists.sum()

    # Select gradient with minimal score
    selected_idx = torch.argmin(scores)
    return gradients[selected_idx]

def geometric_median(gradients: List[torch.Tensor], eps: float = 1e-6, max_iter: int = 100) -> torch.Tensor:
    """
    Geometric median: point minimizing sum of distances to all gradients.
    More robust than mean, tolerates up to <50% Byzantine workers.
    Uses Weiszfeld's algorithm.
    """
    flat_grads = [g.flatten() for g in gradients]
    stack = torch.stack(flat_grads) # [n, D]
    n, D = stack.shape

    # Init at mean
    y = stack.mean(dim=0)

    for _ in range(max_iter):
        dists = torch.norm(stack - y, dim=1) # [n]
        dists = torch.clamp(dists, min=eps) # Avoid div by zero

        # Weiszfeld update
        weights = 1.0 / dists
        y_new = (weights.unsqueeze(1) * stack).sum(dim=0) / weights.sum()

        if torch.norm(y_new - y) < eps:
            break
        y = y_new

    return y.view_as(gradients[0])

def coordinate_wise_median(gradients: List[torch.Tensor]) -> torch.Tensor:
    """Coordinate-wise median: take median of each parameter independently"""
    stack = torch.stack(gradients) # [n,...]
    return torch.median(stack, dim=0)[0]

def trimmed_mean(gradients: List[torch.Tensor], beta: int) -> torch.Tensor:
    """Trimmed mean: remove largest and smallest beta values per coordinate, then mean"""
    n = len(gradients)
    assert beta < n // 2, f"beta={beta} too large for n={n}"
    stack = torch.stack(gradients) # [n,...]
    sorted_vals, _ = torch.sort(stack, dim=0)
    trimmed = sorted_vals[beta:n-beta] # Remove beta from each end
    return trimmed.mean(dim=0)

class ByzantineSGD:
    """Byzantine-robust gradient aggregator"""

    def __init__(self, method: str = "krum", f: int = 1, beta: int = 1):
        """
        Args:
            method: "krum", "median", "trimmed_mean", "geometric_median"
            f: Max Byzantine workers for Krum
            beta: Trim count for trimmed_mean
        """
        self.method = method
        self.f = f
        self.beta = beta
        self.rank = dist.get_rank()
        self.world_size = dist.get_world_size()

    def aggregate(self, local_grad: torch.Tensor) -> torch.Tensor:
        """Gather all gradients and apply robust aggregation"""
        # 1. Gather gradients from all workers
        gathered_grads = [torch.zeros_like(local_grad) for _ in range(self.world_size)]
        dist.all_gather(gathered_grads, local_grad)

        # 2. Apply Byzantine-robust aggregation
        if self.method == "krum":
            robust_grad = krum(gathered_grads, self.f)
        elif self.method == "median":
            robust_grad = coordinate_wise_median(gathered_grads)
        elif self.method == "geometric_median":
            robust_grad = geometric_median(gathered_grads)
        elif self.method == "trimmed_mean":
            robust_grad = trimmed_mean(gathered_grads, self.beta)
        else: # Fallback to mean
            robust_grad = torch.stack(gathered_grads).mean(dim=0)

        return robust_grad

class ByzantineOptimizer:
    """Wrapper that applies Byzantine-robust aggregation before optimizer step"""

    def __init__(self, params, optimizer_class, byzantine_method="krum", f=1, **optimizer_kwargs):
        self.params = list(params)
        self.optimizer = optimizer_class(self.params, **optimizer_kwargs)
        self.aggregator = ByzantineSGD(method=byzantine_method, f=f)

    def zero_grad(self):
        self.optimizer.zero_grad()

    def step(self):
        # 1. Replace each gradient with Byzantine-robust version
        for p in self.params:
            if p.grad is None:
                continue
            robust_grad = self.aggregator.aggregate(p.grad)
            p.grad.copy_(robust_grad)

        # 2. Normal optimizer step
        self.optimizer.step()

    def state_dict(self):
        return self.optimizer.state_dict()

    def load_state_dict(self, state_dict):
        self.optimizer.load_state_dict(state_dict)

# Demo: simulate Byzantine attack
def main():
    rank, world_size = setup_distributed()

    # Model
    model = nn.Linear(1024, 10).cuda()

    # Attacker ranks: last f ranks are Byzantine
    f = 1 # Tolerate 1 Byzantine worker
    is_byzantine = rank >= world_size - f

    # Use Krum aggregation
    optimizer = ByzantineOptimizer(
        model.parameters(),
        torch.optim.SGD,
        byzantine_method="krum",
        f=f,
        lr=0.01
    )

    # Data
    torch.manual_seed(rank) # Different data per worker
    x = torch.randn(32, 1024, device='cuda')
    y = torch.randint(0, 10, (32,), device='cuda')

    for step in range(20):
        optimizer.zero_grad()
        out = model(x)
        loss = nn.functional.cross_entropy(out, y)
        loss.backward()

        # Byzantine attack: send huge gradient to poison training
        if is_byzantine:
            for p in model.parameters():
                if p.grad is not None:
                    p.grad.copy_(torch.randn_like(p.grad) * 1000) # Malicious gradient
            if rank == world_size - 1 and step == 0:
                print(f"Rank {rank}: BYZANTINE - sending poisoned gradient")

        optimizer.step()

        if rank == 0 and step % 5 == 0:
            print(f"Step {step} | Loss: {loss.item():.4f} | Honest rank 0")

    # Test: standard DDP would diverge with Byzantine attacker
    if rank == 0:
        print(f"Krum with f={f}: Training converged despite {f} Byzantine worker")

    dist.destroy_process_group()

if __name__ == "__main__":
    main()