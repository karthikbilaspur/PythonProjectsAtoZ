#!/usr/bin/env python3
import ray
import numpy as np
import time
from typing import Dict, List, Any
import argparse

# Ray actor: stateful worker that lives on a node and keeps data in memory
@ray.remote(num_cpus=1, num_gpus=0.1) # resource spec per actor
class ShardedCounter:
    """Example: each actor owns a shard of a distributed counter."""
    def __init__(self, shard_id: int):
        self.shard_id = shard_id
        self.count = 0
        self.local_data = {} # arbitrary state
        print(f"Actor {shard_id} started on {ray.util.get_node_ip_address()}")

    def increment(self, n: int = 1) -> int:
        self.count += n
        return self.count

    def set_item(self, key: str, value: Any):
        self.local_data[key] = value

    def get_item(self, key: str) -> Any:
        return self.local_data.get(key)

    def get_stats(self) -> Dict:
        return {
            "shard_id": self.shard_id,
            "count": self.count,
            "keys": len(self.local_data),
            "node": ray.util.get_node_ip_address(),
            "pid": os.getpid()
        }

@ray.remote
class ParameterServer:
    """Classic PS: holds large weights, workers pull/push updates."""
    def __init__(self, dim: int):
        self.weights = np.random.randn(dim).astype(np.float32)
        self.version = 0

    def get_weights(self) -> np.ndarray:
        return self.weights.copy() # Ray serializes numpy zero-copy

    def apply_gradient(self, grad: np.ndarray):
        # SGD step
        self.weights -= 0.01 * grad
        self.version += 1

    def get_version(self) -> int:
        return self.version

@ray.remote
class Worker:
    """Stateless worker that pulls from PS, computes, pushes grad."""
    def __init__(self, worker_id: int, ps: ray.actor.ActorHandle):
        self.id = worker_id
        self.ps = ps

    def train_step(self, data_batch: np.ndarray) -> float:
        # 1. Pull latest weights
        w = ray.get(self.ps.get_weights.remote())
        # 2. Fake gradient: grad = x * (w @ x - y).mean()
        pred = data_batch @ w
        loss = np.mean(pred ** 2) # dummy loss
        grad = data_batch.T @ pred / len(data_batch)
        # 3. Push gradient
        self.ps.apply_gradient.remote(grad)
        return float(loss)

@ray.remote
class Aggregator:
    """Stateful aggregator: collects results from many tasks without returning to driver."""
    def __init__(self):
        self.total = 0.0
        self.count = 0

    def add(self, x: float):
        self.total += x
        self.count += 1

    def result(self) -> float:
        return self.total / self.count if self.count else 0.0

def demo_sharded_counters():
    print("\n=== Demo 1: Sharded Counters ===")
    # Spawn 4 actors. Ray places them on available nodes/CPUs.
    shards = [ShardedCounter.remote(i) for i in range(4)]

    # Increment shards in parallel. Each call returns an ObjectRef future.
    refs = []
    for i, actor in enumerate(shards):
        refs.append(actor.increment.remote(10 + i)) # different amounts

    # Block and get results
    results = ray.get(refs)
    print("Counts:", results)

    # Actors keep state: call again
    refs = [s.increment.remote(1) for s in shards]
    print("Counts after +1:", ray.get(refs))

    # Inspect placement
    stats = ray.get([s.get_stats.remote() for s in shards])
    for st in stats:
        print(f"Shard {st['shard_id']}: count={st['count']} on node={st['node']} pid={st['pid']}")

def demo_parameter_server():
    print("\n=== Demo 2: Parameter Server Training ===")
    dim = 10000
    ps = ParameterServer.remote(dim)
    workers = [Worker.remote(i, ps) for i in range(8)]

    # Generate fake data batches
    data = [np.random.randn(64, dim).astype(np.float32) for _ in range(32)]

    # Launch training steps async
    start = time.time()
    loss_refs = []
    for batch in data:
        w = workers[len(loss_refs) % len(workers)] # round-robin
        loss_refs.append(w.train_step.remote(batch))

    losses = ray.get(loss_refs)
    ps_version = ray.get(ps.get_version.remote())
    dt = time.time() - start
    print(f"Ran {len(data)} steps across {len(workers)} workers in {dt:.2f}s")
    print(f"Final PS version: {ps_version}, avg loss: {np.mean(losses):.4f}")

def demo_aggregator():
    print("\n=== Demo 3: Tree Aggregation without Driver Bottleneck ===")
    # Driver would OOM if it ray.get() 1M results. Use an actor to aggregate.
    agg = Aggregator.remote()

    @ray.remote
    def produce(i: int) -> float:
        return float(i * i % 1000)

    # Launch 100k tasks, each sends result to aggregator actor via.remote()
    refs = []
    for i in range(100_000):
        refs.append(agg.add.remote(ray.get(produce.remote(i)))) # bad: driver still waits
    # Better: let tasks call agg directly
    @ray.remote
    def produce_and_send(i: int, agg: ray.actor.ActorHandle):
        val = float(i * i % 1000)
        agg.add.remote(val)

    ray.get([produce_and_send.remote(i, agg) for i in range(100_000)])
    result = ray.get(agg.result.remote())
    print("Aggregated result:", result)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--address", default="auto", help="Ray address. 'auto' = local cluster")
    parser.add_argument("--demo", choices=["counters", "ps", "agg", "all"], default="all")
    args = parser.parse_args()

    # Connect to cluster or start local
    if args.address == "auto":
        ray.init() # starts local cluster
    else:
        ray.init(address=args.address)
    print("Ray cluster:", ray.cluster_resources())

    if args.demo in ("counters", "all"):
        demo_sharded_counters()
    if args.demo in ("ps", "all"):
        demo_parameter_server()
    if args.demo in ("agg", "all"):
        demo_aggregator()

    ray.shutdown()

if __name__ == "__main__":
    import os # used in ShardedCounter
    main()