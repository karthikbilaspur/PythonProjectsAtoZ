"""
172_async_db_pool.py
asyncpg connection pool for high-throughput DB access
Run: python 172_async_db_pool.py
Requires Postgres: docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=postgres postgres:15

pip install asyncpg fastapi uvicorn[standard]
"""
import asyncio
import os
import time
import random
from contextlib import asynccontextmanager
from typing import List, Dict, Any, Optional
import asyncpg
from asyncpg import Pool, Connection, Record
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

PG_DSN = os.getenv("PG_DSN", "postgresql://postgres:postgres@localhost:5432/postgres")
POOL: Optional[Pool] = None

# ==================== POOL LIFECYCLE ====================
async def init_pool():
    """Create global pool. Call once at startup."""
    global POOL
    if POOL is None:
        print("Creating asyncpg pool...")
        POOL = await asyncpg.create_pool(
            dsn=PG_DSN,
            min_size=10, # keep 10 conns warm
            max_size=50, # burst to 50 under load
            max_queries=50000, # recycle conn after 50k queries to avoid memory leaks
            max_inactive_connection_lifetime=300, # close idle >5min
            command_timeout=5, # 5s query timeout
            statement_cache_size=100, # cache prepared statements per conn
        )
        print(f"Pool created: {POOL.get_min_size()}-{POOL.get_max_size()} conns")

        # Create table
        async with POOL.acquire() as conn:
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    id BIGSERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    event_type TEXT NOT NULL,
                    value DOUBLE PRECISION,
                    ts TIMESTAMPTZ DEFAULT NOW()
                );
                CREATE INDEX IF NOT EXISTS idx_events_user_ts ON events (user_id, ts DESC);
            """)
        print("Table ensured")

async def close_pool():
    global POOL
    if POOL:
        await POOL.close()
        print("Pool closed")

# FastAPI lifespan to manage pool
@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_pool()
    yield
    await close_pool()

app = FastAPI(lifespan=lifespan)

# ==================== REPOSITORY LAYER ====================
async def insert_event(user_id: int, event_type: str, value: float) -> int:
    """Single insert. Uses prepared statement automatically."""
    async with POOL.acquire() as conn: # returns conn to pool on exit
        row = await conn.fetchrow(
            "INSERT INTO events (user_id, event_type, value) VALUES ($1, $2, $3) RETURNING id",
            user_id, event_type, value
        )
        return row["id"]

async def batch_insert(events: List[tuple]) -> None:
    """
    Bulk insert 10k+ rows/s. Uses executemany with prepared statement.
    events: [(user_id, event_type, value),...]
    """
    if not events:
        return
    async with POOL.acquire() as conn:
        async with conn.transaction(): # one TX for all rows
            await conn.executemany(
                "INSERT INTO events (user_id, event_type, value) VALUES ($1, $2, $3)",
                events
            )

async def get_user_events(user_id: int, limit: int = 100) -> List[Record]:
    """Read query. Returns asyncpg.Record objects."""
    async with POOL.acquire() as conn:
        # Prepared statement cached per connection
        rows = await conn.fetch(
            "SELECT id, event_type, value, ts FROM events WHERE user_id = $1 ORDER BY ts DESC LIMIT $2",
            user_id, limit
        )
        return rows

async def get_aggregate(user_id: int) -> Optional[Dict[str, Any]]:
    """Example: sum + count per user"""
    async with POOL.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT COUNT(*) as cnt, COALESCE(SUM(value), 0) as total FROM events WHERE user_id = $1",
            user_id
        )
        return dict(row) if row else None

# ==================== FASTAPI ENDPOINTS ====================
class EventIn(BaseModel):
    user_id: int
    event_type: str
    value: float

class BatchIn(BaseModel):
    events: List[EventIn]

@app.post("/event")
async def post_event(e: EventIn):
    """Single insert. Target: <5ms p99"""
    try:
        eid = await insert_event(e.user_id, e.event_type, e.value)
        return {"id": eid}
    except Exception as ex:
        raise HTTPException(500, str(ex))

@app.post("/batch")
async def post_batch(b: BatchIn):
    """Batch insert. 1k events per call = 100k RPS with 100 req/s"""
    try:
        tuples = [(e.user_id, e.event_type, e.value) for e in b.events]
        await batch_insert(tuples)
        return {"inserted": len(tuples)}
    except Exception as ex:
        raise HTTPException(500, str(ex))

@app.get("/events/{user_id}")
async def get_events(user_id: int, limit: int = 100):
    rows = await get_user_events(user_id, limit)
    return {"events": [dict(r) for r in rows]}

@app.get("/agg/{user_id}")
async def get_agg(user_id: int):
    res = await get_aggregate(user_id)
    return res or {"cnt": 0, "total": 0}

@app.get("/health")
async def health():
    try:
        async with POOL.acquire() as conn:
            await conn.execute("SELECT 1")
        return {"status": "ok", "pool_size": POOL.get_size(), "idle": POOL.get_idle_size()}
    except Exception as e:
        return {"status": "error", "msg": str(e)}, 503

# ==================== LOAD TEST ====================
async def load_test():
    """Simulate 10k RPS: 10 concurrent tasks, each batch 1000 rows"""
    await init_pool()
    start = time.perf_counter()
    total = 0

    async def worker(n: int):
        nonlocal total
        batch = [(random.randint(1, 10000), "click", random.uniform(1, 100)) for _ in range(1000)]
        for _ in range(10): # 10 * 1k = 10k rows per worker
            await batch_insert(batch)
            total += len(batch)

    await asyncio.gather(*[worker(i) for i in range(10)]) # 10 workers * 10k = 100k rows
    elapsed = time.perf_counter() - start
    print(f"Inserted {total} rows in {elapsed:.2f}s = {total/elapsed:.0f} rows/s")

    # Test read
    start = time.perf_counter()
    await asyncio.gather(*[get_user_events(random.randint(1, 10000)) for _ in range(1000)])
    elapsed = time.perf_counter() - start
    print(f"1000 reads in {elapsed:.2f}s = {1000/elapsed:.0f} QPS")

    await close_pool()

# ==================== CLI ====================
if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        asyncio.run(load_test())
    else:
        import uvicorn
        uvicorn.run("172_async_db_pool:app", host="0.0.0.0", port=8000, workers=1)