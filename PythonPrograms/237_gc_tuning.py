#!/usr/bin/env python3
import gc
import time
import sys
import statistics
import argparse
from contextlib import contextmanager

@contextmanager
def measure_gc_pause():
    """Context manager that measures time spent in GC during the block"""
    callbacks = []
    pause_start = None
    pauses = []

    def gc_callback(phase, info):
        nonlocal pause_start
        if phase == 'start':
            pause_start = time.perf_counter()
        elif phase == 'stop' and pause_start is not None:
            pauses.append(time.perf_counter() - pause_start)
            pause_start = None

    gc.callbacks.append(gc_callback)
    try:
        yield pauses
    finally:
        gc.callbacks.remove(gc_callback)

def build_large_graph(num_nodes=5_000_000, cycle_ratio=0.1):
    """
    Build a large object graph to stress GC.
    cycle_ratio = fraction of objects in cycles vs linear chains
    """
    print(f"Building graph: {num_nodes:,} nodes, {cycle_ratio*100:.0f}% in cycles")
    root = []
    cycles = []
    linear = []

    for i in range(num_nodes):
        if i % 100000 == 0:
            print(f" {i:,}/{num_nodes:,}")

        node = {'id': i, 'data': [0] * 8, 'refs': []} # ~200 bytes per node

        if i < num_nodes * cycle_ratio:
            # Make cycles: each node points to 2 random previous nodes
            if len(cycles) >= 2:
                node['refs'] = [cycles[i % len(cycles)], cycles[(i*3) % len(cycles)]]
            cycles.append(node)
        else:
            # Linear chain
            if linear:
                linear[-1]['refs'].append(node)
            linear.append(node)
        root.append(node)

    print(f"Graph built. ~{sys.getsizeof(root) + num_nodes * 250 / 1e9:.1f} GB estimated")
    return root

def run_gc_benchmark(gc_threshold, alloc_batches=10, nodes_per_batch=1_000_000):
    """Run allocation cycles and measure GC pauses"""
    gc.set_threshold(*gc_threshold)
    print(f"\n=== Testing GC thresholds: {gc_threshold} ===")
    print(f"Current: {gc.get_threshold()}")
    print(f"Counts: {gc.get_count()}")

    all_pauses = []
    total_start = time.perf_counter()

    for batch in range(alloc_batches):
        with measure_gc_pause() as pauses:
            # Allocate a batch that will survive
            _ = build_large_graph(nodes_per_batch, cycle_ratio=0.2)
            # Force a collection of gen 2 to measure worst-case
            gc.collect(2)

        if pauses:
            all_pauses.extend(pauses)
            print(f"Batch {batch+1}: {len(pauses)} collections, max pause {max(pauses)*1000:.1f}ms")

        # Clear counts so next batch is independent
        print(f" Gen counts after batch: {gc.get_count()}")

    total_time = time.perf_counter() - total_start

    if all_pauses:
        print(f"\n--- Results for {gc_threshold} ---")
        print(f"Total time: {total_time:.1f}s")
        print(f"GC runs: {len(all_pauses)}")
        print(f"Total pause time: {sum(all_pauses):.2f}s, {sum(all_pauses)/total_time*100:.1f}% of runtime")
        print(f"Pause stats ms: min={min(all_pauses)*1000:.1f}, "
              f"p50={statistics.median(all_pauses)*1000:.1f}, "
              f"p95={statistics.quantiles(all_pauses, n=20)[18]*1000:.1f}, "
              f"max={max(all_pauses)*1000:.1f}")
    else:
        print("No GC pauses recorded")

    return all_pauses

def disable_gc_test():
    """Show what happens with GC fully disabled - only refcounting"""
    print("\n=== Testing with GC DISABLED ===")
    gc.disable()
    start = time.perf_counter()
    _ = build_large_graph(3_000_000, cycle_ratio=0.0) # no cycles, refcount handles it
    print(f"Time with GC disabled: {time.perf_counter() - start:.1f}s")
    print("Leaked cycles:", gc.collect()) # collect once at end
    gc.enable()

def main():
    parser = argparse.ArgumentParser(description="Tune CPython GC for large heaps")
    parser.add_argument('--heap-gb', type=float, default=10,
                        help='Target heap size in GB to simulate')
    parser.add_argument('--test-thresholds', action='store_true',
                        help='Run through multiple threshold configs')
    args = parser.parse_args()

    print(f"Python {sys.version}")
    print(f"Default GC thresholds: {gc.get_threshold()}")
    print(f"GC is_enabled: {gc.isenabled()}")

    # Estimate nodes needed for target heap: ~250 bytes per node with payload
    nodes = int(args.heap_gb * 1e9 / 250)
    nodes = min(nodes, 50_000_000) # cap for sanity
    print(f"Target {args.heap_gb}GB -> ~{nodes:,} nodes")

    if args.test_thresholds:
        # Test suite: default is (700, 10, 10)
        # For 1TB heaps, gen2 collections are brutal. Raise gen0 to delay gen1/gen2.
        configs = [
            (700, 10, 10), # CPython default
            (2000, 20, 20), # 3x slower promotion
            (10000, 50, 50), # 15x slower promotion
            (100000, 100, 100), # Very lazy gen2
            (1000000, 1000, 1000), # Extreme: gen2 almost never runs
        ]
        results = {}
        for cfg in configs:
            gc.collect() # clean slate
            pauses = run_gc_benchmark(cfg, alloc_batches=3, nodes_per_batch=nodes//3)
            results[cfg] = pauses
            time.sleep(1)

        print("\n=== Summary ===")
        for cfg, pauses in results.items():
            if pauses:
                print(f"{str(cfg):<20} max={max(pauses)*1000:.0f}ms, "
                      f"avg={statistics.mean(pauses)*1000:.0f}ms, runs={len(pauses)}")
            else:
                print(f"{str(cfg):<20} no pauses")

        disable_gc_test()
    else:
        # Single run with current settings
        run_gc_benchmark(gc.get_threshold(), alloc_batches=2, nodes_per_batch=nodes//2)

if __name__ == "__main__":
    main()