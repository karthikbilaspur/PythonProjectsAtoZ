#!/usr/bin/env python3
import dask
from dask import delayed, base
from dask.distributed import Client, LocalCluster
from dask.dot import dot_graph
import pandas as pd
import numpy as np
import os
import time
from pathlib import Path
from typing import List, Dict, Any, Tuple
import hashlib

# Simulate an ETL: Ingest partitioned CSVs -> validate -> enrich -> dedupe -> write parquet shards

def setup_fake_data(root: Path, n_parts: int = 8):
    """Create sharded CSVs to simulate S3 or HDFS layout."""
    root.mkdir(exist_ok=True)
    for i in range(n_parts):
        df = pd.DataFrame({
            "user_id": np.random.randint(0, 1_000_000, 100_000),
            "event": np.random.choice(["click", "view", "buy"], 100_000),
            "ts": pd.date_range("2026-01-01", periods=100_000, freq="s"),
            "value": np.random.rand(100_000) * 100,
            "part": i
        })
        # Inject some duplicates and bad rows
        if i % 3 == 0:
            df.loc[0:100, "user_id"] = df.loc[1000:1100, "user_id"].values # dupes
            df.loc[200, "value"] = -999 # invalid
        df.to_csv(root / f"part-{i:02d}.csv", index=False)
    print(f"Created {n_parts} parts at {root}")

# Define atomic ETL tasks. Each is pure and serializable.
@delayed(pure=True)
def ingest(csv_path: Path) -> pd.DataFrame:
    """Task: read one partition. Returns DataFrame."""
    print(f"Ingest {csv_path.name}")
    df = pd.read_csv(csv_path, parse_dates=["ts"])
    return df

@delayed(pure=True)
def validate(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
    """Task: drop bad rows, return cleaned df + stats."""
    bad_mask = (df["value"] < 0) | (df["user_id"].isna())
    stats = {
        "rows_in": len(df),
        "rows_dropped": int(bad_mask.sum()),
        "file": df["part"].iloc[0] if len(df) else -1
    }
    df_clean = df[~bad_mask].copy()
    return df_clean, stats

@delayed(pure=True)
def enrich(df: pd.DataFrame, dim_table: pd.DataFrame) -> pd.DataFrame:
    """Task: join with small dimension table. Dim is broadcast."""
    # Simulate: add user_tier by hashing user_id
    df["user_tier"] = df["user_id"].apply(lambda x: hashlib.md5(str(x).encode()).hexdigest()[0])
    # Join with dim_table on user_tier
    df = df.merge(dim_table, on="user_tier", how="left")
    return df

@delayed(pure=True)
def make_block(df: pd.DataFrame, key: str) -> pd.DataFrame:
    """Task: sort + set index for efficient dedupe downstream."""
    return df.set_index(key).sort_index()

@delayed(pure=True)
def dedupe_blocks(blocks: List[pd.DataFrame]) -> pd.DataFrame:
    """Task: concat sorted blocks and drop duplicates on index.
    Assumes blocks are pre-sorted by key for O(n) merge dedupe."""
    if not blocks:
        return pd.DataFrame()
    # Since blocks are sorted, we can concat then drop_duplicates keeps first
    df = pd.concat(blocks)
    # Index is user_id, keep last event by ts
    df = df.sort_values("ts").groupby(level=0).tail(1)
    return df

@delayed(pure=True)
def write_parquet(df: pd.DataFrame, out_path: Path, shard_id: int) -> str:
    """Task: write one output shard."""
    out_path.mkdir(exist_ok=True)
    file = out_path / f"shard-{shard_id:04d}.parquet"
    df.to_parquet(file, index=True, compression="snappy")
    return str(file)

@delayed(pure=True)
def collect_stats(stats_list: List[Dict]) -> Dict:
    """Task: aggregate stats from all validate tasks."""
    total_in = sum(s["rows_in"] for s in stats_list)
    total_drop = sum(s["rows_dropped"] for s in stats_list)
    return {"total_rows": total_in, "dropped": total_drop, "pct_drop": total_drop / total_in * 100}

def build_custom_graph(
    input_dir: Path,
    output_dir: Path,
    dim_table: pd.DataFrame,
    dedupe_key: str = "user_id"
) -> Dict[str, Any]:
    """
    Manually construct Dask task graph.
    Returns dict of delayed objects. Nothing executes yet.
    """
    csv_files = sorted(input_dir.glob("part-*.csv"))
    n_shards_out = 4 # repartition on write

    # Stage 1: ingest + validate. Returns List[(df, stats)]
    validated = [validate(ingest(p)) for p in csv_files]

    # Unzip into dfs and stats
    dfs = [v[0] for v in validated]
    stats = [v[1] for v in validated]

    # Stage 2: broadcast enrich. Pass same dim_table object to all.
    dim_del = delayed(dim_table) # wrap so Dask knows it’s a dependency
    enriched = [enrich(df, dim_del) for df in dfs]

    # Stage 3: repartition for dedupe. Hash user_id to assign output shard.
    # We make n_shards_out blocks by filtering. This avoids one giant concat.
    blocks_by_shard: List[List[Any]] = [[] for _ in range(n_shards_out)]

    for df in enriched:
        # Split each input df into n_shards_out pieces. This is a custom shuffle.
        # In real ETL you’d use dask.dataframe.shuffle, but here we show manual.
        @delayed
        def split_for_shuffle(df, n_shards):
            # Hash to shard
            shard_col = df["user_id"].apply(lambda x: hash(x) % n_shards)
            return [df[shard_col == i] for i in range(n_shards)]
        splits = split_for_shuffle(df, n_shards_out)
        for i in range(n_shards_out):
            # splits[i] is a delayed object representing one shard
            blocks_by_shard[i].append(make_block(splits[i], dedupe_key))

    # Stage 4: dedupe each output shard independently
    deduped_shards = [dedupe_blocks(blocks) for blocks in blocks_by_shard]

    # Stage 5: write shards
    written = [
        write_parquet(deduped_shards[i], output_dir, i)
        for i in range(n_shards_out)
    ]

    # Side output: stats
    final_stats = collect_stats(stats)

    # Return the graph leaves. Dask figures out full DAG from dependencies.
    return {
        "outputs": written,
        "stats": final_stats,
        "dask_keys": written + [final_stats] # all leaves
    }

def main():
    root = Path("./etl_demo")
    in_dir = root / "input"
    out_dir = root / "output"
    if out_dir.exists():
        import shutil; shutil.rmtree(out_dir)

    setup_fake_data(in_dir, n_parts=8)

    # Small dim table to broadcast
    dim_table = pd.DataFrame({
        "user_tier": list("0123456789abcdef"),
        "tier_name": ["bronze", "silver", "gold"] * 5 + ["gold"]
    })

    # Build graph. No computation yet.
    graph = build_custom_graph(in_dir, out_dir, dim_table)

    # Visualize DAG before running
    dask_graph = dask.delayed(graph["dask_keys"]).dask
    dot_graph(dask_graph, filename=str(root / "dag.png"))
    print(f"DAG visualization: {root / 'dag.png'}")

    # Execute with distributed scheduler for monitoring
    cluster = LocalCluster(n_workers=4, threads_per_worker=2, memory_limit="2GB")
    client = Client(cluster)
    print("Dashboard:", client.dashboard_link)

    start = time.time()
    # Compute multiple leaves in one go: Dask merges graphs and shares intermediates
    results = dask.compute(*graph["dask_keys"])
    dt = time.time() - start

    written_files = results[:-1]
    stats = results[-1]

    print("\n=== ETL Complete ===")
    print(f"Time: {dt:.2f}s")
    print("Stats:", stats)
    print("Wrote files:")
    for f in written_files:
        print(" ", f)

    client.close()
    cluster.close()

if __name__ == "__main__":
    main()