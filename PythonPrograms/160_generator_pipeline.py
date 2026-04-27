"""
160_generator_pipeline.py
Memory-efficient data pipeline with generators
Run: python 160_generator_pipeline.py
No external deps. Uses generator chaining + yield for lazy streaming.

Simulates: read 10M rows CSV -> filter -> transform -> batch -> load
Peak memory: ~few MB regardless of input size
"""
import csv
import time
import json
import itertools
from typing import Iterator, Iterable, Callable, TypeVar, Any
from pathlib import Path

T = TypeVar('T')
U = TypeVar('U')

# ==================== STAGE 1: SOURCE ====================
def read_large_csv(path: str) -> Iterator[dict]:
    """
    Generator: yields one row at a time. Never loads full file.
    Memory: O(1) - only current line in RAM
    """
    with open(path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            # Add line number for debugging
            row['_line'] = i + 2 # +2: header + 1-indexed
            yield row

def generate_fake_data(n: int = 10_000_000) -> Iterator[dict]:
    """For demo: generate rows instead of reading file"""
    for i in range(n):
        yield {
            "id": i,
            "user_id": i % 100_000,
            "amount": (i * 17) % 1000 + 1.5,
            "status": "ok" if i % 10!= 0 else "err",
            "ts": 1700000000 + i,
            "_line": i + 1
        }

# ==================== STAGE 2: TRANSFORM ====================
def filter_valid(rows: Iterable[dict]) -> Iterator[dict]:
    """Stage: drop bad rows. Generator in, generator out."""
    for row in rows:
        if row.get("status") == "ok" and float(row["amount"]) > 0:
            yield row

def map_fields(rows: Iterable[dict]) -> Iterator[dict]:
    """Stage: transform + add computed fields"""
    for row in rows:
        yield {
            "user_id": int(row["user_id"]),
            "amount_cents": int(float(row["amount"]) * 100), # avoid float issues
            "date": time.strftime("%Y-%m-%d", time.gmtime(int(row["ts"]))),
            "source_line": row["_line"]
        }

def enrich(rows: Iterable[dict]) -> Iterator[dict]:
    """
    Stage: pretend to call API/cache for enrichment
    Key: still streaming. If you batch API calls, do it in next stage.
    """
    for row in rows:
        # Simulate expensive lookup without blocking pipeline
        row["user_tier"] = "gold" if row["user_id"] % 100 == 0 else "basic"
        yield row

# ==================== STAGE 3: BATCHING ====================
def batch(rows: Iterable[T], size: int) -> Iterator[List[T]]:
    """
    Batch items for bulk DB insert. Still lazy.
    Memory: O(batch_size), not O(total_rows)
    """
    it = iter(rows)
    while True:
        chunk = list(itertools.islice(it, size))
        if not chunk:
            break
        yield chunk

# ==================== STAGE 4: SINK ====================
def load_to_db(batches: Iterable[List[dict]]) -> int:
    """
    Sink: consume batches and 'insert' to DB
    Returns total rows processed
    """
    total = 0
    for batch in batches:
        # Simulate bulk insert: executemany("INSERT...", batch)
        total += len(batch)
        if total % 100_000 == 0:
            print(f" Inserted {total:,} rows...")
    return total

# ==================== UTILS ====================
def take(iterable: Iterable[T], n: int) -> Iterator[T]:
    """Utility: take first n items from any generator"""
    return itertools.islice(iterable, n)

def tap(iterable: Iterable[T], func: Callable[[T], Any]) -> Iterator[T]:
    """Utility: peek at items without consuming. Like tee but for side effects"""
    for item in iterable:
        func(item)
        yield item

def count(iterable: Iterable[Any]) -> int:
    """Utility: count items in generator by consuming it"""
    return sum(1 for _ in iterable)

# ==================== PIPELINE COMPOSITION ====================
def run_pipeline(source: Iterable[dict], batch_size: int = 1000) -> int:
    """
    Compose pipeline: source -> filter -> map -> enrich -> batch -> load
    All lazy. Nothing runs until load_to_db starts consuming.
    """
    pipeline = source
    pipeline = filter_valid(pipeline)
    pipeline = map_fields(pipeline)
    pipeline = enrich(pipeline)
    pipeline = batch(pipeline, batch_size)
    return load_to_db(pipeline)

# ==================== DEMO ====================
def demo_small():
    """Small demo to see data flowing"""
    print("=== Small demo: first 5 rows ===")
    data = generate_fake_data(100)
    pipeline = data
    pipeline = filter_valid(pipeline)
    pipeline = map_fields(pipeline)
    pipeline = enrich(pipeline)
    pipeline = take(pipeline, 5)

    for row in pipeline:
        print(json.dumps(row))

def demo_full():
    """Full demo: 1M rows, measure memory/time"""
    print("\n=== Full demo: 1M rows through pipeline ===")
    import tracemalloc
    tracemalloc.start()

    start = time.perf_counter()
    total = run_pipeline(generate_fake_data(1_000_000), batch_size=5000)
    elapsed = time.perf_counter() - start

    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    print(f"\nProcessed {total:,} rows")
    print(f"Time: {elapsed:.2f}s, {total/elapsed:,.0f} rows/s")
    print(f"Memory: current={current/1e6:.2f}MB, peak={peak/1e6:.2f}MB")
    print("Note: peak ~few MB regardless of 1M vs 100M rows")

def demo_from_csv():
    """Example with real CSV file"""
    csv_path = "large_input.csv"
    if not Path(csv_path).exists():
        print(f"\n=== Skipping CSV demo: {csv_path} not found ===")
        print("Create one with: head -n 100000 /dev/urandom | base64 > large_input.csv")
        return

    print(f"\n=== CSV demo: streaming {csv_path} ===")
    start = time.perf_counter()
    total = run_pipeline(read_large_csv(csv_path), batch_size=10000)
    elapsed = time.perf_counter() - start
    print(f"Done: {total:,} rows in {elapsed:.2f}s")

if __name__ == "__main__":
    demo_small()
    demo_full()
    demo_from_csv()