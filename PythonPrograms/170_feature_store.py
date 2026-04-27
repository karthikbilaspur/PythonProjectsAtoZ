"""
170_feature_store.py
Simple feature store: Postgres for offline, Redis for online
Run backfill: python 170_feature_store.py backfill
Run serve: python 170_feature_store.py serve
Run test: python 170_feature_store.py test

pip install redis psycopg2-binary pandas sqlalchemy pyarrow
docker run -d --name pg -e POSTGRES_PASSWORD=postgres -p 5432:5432 postgres:15
docker run -d --name redis -p 6379:6379 redis:7
"""
import sys
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import pandas as pd
import redis
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

PG_URL = "postgresql+psycopg2://postgres:postgres@localhost:5432/postgres"
REDIS_URL = "redis://localhost:6379/0"
FEATURE_TABLE = "fs_user_features"
ENTITY_KEY = "user_id" # primary entity

# ==================== CONNECTIONS ====================
def get_pg() -> Engine:
    return create_engine(PG_URL, pool_pre_ping=True)

def get_redis() -> redis.Redis:
    return redis.from_url(REDIS_URL, decode_responses=True)

# ==================== SCHEMA ====================
DDL = f"""
CREATE TABLE IF NOT EXISTS {FEATURE_TABLE} (
    {ENTITY_KEY} BIGINT NOT NULL,
    event_timestamp TIMESTAMP NOT NULL,
    feature_1 DOUBLE PRECISION,
    feature_2 DOUBLE PRECISION,
    feature_3 TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    PRIMARY KEY ({ENTITY_KEY}, event_timestamp)
);
CREATE INDEX IF NOT EXISTS idx_{FEATURE_TABLE}_ts ON {FEATURE_TABLE} (event_timestamp);
CREATE INDEX IF NOT EXISTS idx_{FEATURE_TABLE}_entity ON {FEATURE_TABLE} ({ENTITY_KEY});
"""

# ==================== OFFLINE STORE: BATCH WRITE ====================
def backfill_features():
    """
    Simulate batch feature computation. In prod: Spark/Flink writes here daily.
    For demo: generate fake data for 1000 users, 30 days history.
    """
    pg = get_pg()
    with pg.begin() as conn:
        conn.execute(text(DDL))
        print("Table ensured")

    # Generate fake data
    rows = []
    now = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    for day in range(30):
        ts = now - timedelta(days=day)
        for uid in range(1, 1001): # 1k users
            rows.append({
                "user_id": uid,
                "event_timestamp": ts,
                "feature_1": round(100 + day + uid % 10 + (uid % 7), 2),
                "feature_2": round((uid * day) % 100 / 10, 2),
                "feature_3": f"cat_{uid % 5}",
            })

    df = pd.DataFrame(rows)
    print(f"Writing {len(df)} rows to Postgres...")
    df.to_sql(FEATURE_TABLE, pg, if_exists="append", index=False, method="multi", chunksize=10000)
    print("Backfill done")

# ==================== MATERIALIZATION: PG -> REDIS ====================
def materialize_to_online(lookback_days: int = 1):
    """
    Push latest features per entity from Postgres to Redis for online serving.
    Run this hourly/daily via Airflow after batch job finishes.
    """
    pg = get_pg()
    r = get_redis()

    # Get latest feature vector per user within lookback window
    sql = f"""
    WITH latest AS (
        SELECT {ENTITY_KEY},
               MAX(event_timestamp) as max_ts
        FROM {FEATURE_TABLE}
        WHERE event_timestamp >= NOW() - INTERVAL '{lookback_days} days'
        GROUP BY {ENTITY_KEY}
    )
    SELECT f.*
    FROM {FEATURE_TABLE} f
    JOIN latest l ON f.{ENTITY_KEY} = l.{ENTITY_KEY} AND f.event_timestamp = l.max_ts
    """
    df = pd.read_sql(sql, pg)
    print(f"Materializing {len(df)} users to Redis")

    # Redis schema: key = fs:user_features:{user_id}, value = JSON
    # TTL = 7 days. Older features evicted if not refreshed
    pipe = r.pipeline()
    for _, row in df.iterrows():
        uid = int(row[ENTITY_KEY])
        key = f"fs:user_features:{uid}"
        # Store as hash for partial reads, or JSON for simplicity
        val = {
            "feature_1": float(row["feature_1"]) if pd.notna(row["feature_1"]) else None,
            "feature_2": float(row["feature_2"]) if pd.notna(row["feature_2"]) else None,
            "feature_3": row["feature_3"],
            "event_timestamp": row["event_timestamp"].isoformat(),
        }
        pipe.set(key, json.dumps(val), ex=7 * 86400)
        if len(pipe) >= 1000:
            pipe.execute()
            pipe = r.pipeline()
    pipe.execute()
    print("Materialization done")

# ==================== ONLINE STORE: LOW LATENCY READ ====================
def get_online_features(user_ids: List[int]) -> Dict[int, Optional[Dict[str, Any]]]:
    """
    Online serving: <5ms from Redis. Used by model server at predict time.
    """
    if not user_ids:
        return {}
    r = get_redis()
    keys = [f"fs:user_features:{uid}" for uid in user_ids]
    vals = r.mget(keys) # batch read
    res = {}
    for uid, v in zip(user_ids, vals):
        res[uid] = json.loads(v) if v else None
    return res

# ==================== OFFLINE STORE: POINT-IN-TIME READ ====================
def get_offline_features(
    entity_df: pd.DataFrame, # columns: [user_id, event_timestamp]
    feature_view: str = FEATURE_TABLE,
) -> pd.DataFrame:
    """
    Training: point-in-time correct join. For each row in entity_df, get features
    as_of event_timestamp. Prevents label leakage.
    """
    if entity_df.empty:
        return pd.DataFrame()

    pg = get_pg()
    # Create temp table with entity + timestamp
    entity_df = entity_df[[ENTITY_KEY, "event_timestamp"]].copy()
    entity_df["event_timestamp"] = pd.to_datetime(entity_df["event_timestamp"])

    with pg.begin() as conn:
        entity_df.to_sql("tmp_entity", conn, if_exists="replace", index=False)

        # As-of join: latest features <= event_timestamp per entity
        sql = f"""
        SELECT e.{ENTITY_KEY},
               e.event_timestamp as label_ts,
               f.feature_1,
               f.feature_2,
               f.feature_3,
               f.event_timestamp as feature_ts
        FROM tmp_entity e
        LEFT JOIN LATERAL (
            SELECT *
            FROM {feature_view}
            WHERE {ENTITY_KEY} = e.{ENTITY_KEY}
              AND event_timestamp <= e.event_timestamp
            ORDER BY event_timestamp DESC
            LIMIT 1
        ) f ON true
        """
        out = pd.read_sql(sql, conn)
        conn.execute(text("DROP TABLE tmp_entity"))
    return out

# ==================== FLASK SERVING API ====================
from flask import Flask, request, jsonify

app = Flask(__name__)

@app.route("/health")
def health():
    try:
        get_redis().ping()
        return jsonify({"status": "ok"})
    except Exception as e:
        return jsonify({"status": "error", "msg": str(e)}), 503

@app.route("/features", methods=["POST"])
def features():
    """
    POST {"user_ids": [1,2,3]}
    Returns latest features per user from Redis
    """
    data = request.get_json(force=True)
    user_ids = data.get("user_ids", [])
    if not isinstance(user_ids, list):
        return jsonify({"error": "user_ids must be list"}), 400

    start = time.perf_counter()
    feats = get_online_features(user_ids)
    latency_ms = (time.perf_counter() - start) * 1000

    return jsonify({
        "features": feats,
        "latency_ms": round(latency_ms, 2),
        "found": sum(1 for v in feats.values() if v is not None)
    })

def serve():
    # Materialize latest before serving for demo
    materialize_to_online(lookback_days=30)
    app.run(host="0.0.0.0", port=5001, debug=False)

# ==================== TEST ====================
def test():
    print("1. Backfill...")
    backfill_features()

    print("\n2. Materialize...")
    materialize_to_online(lookback_days=30)

    print("\n3. Online read...")
    feats = get_online_features([1, 2, 999, 9999]) # 9999 not exist
    for uid, f in feats.items():
        print(f"user {uid}: {f}")

    print("\n4. Offline point-in-time...")
    entity_df = pd.DataFrame({
        "user_id": [1, 1, 2],
        "event_timestamp": [
            datetime.utcnow() - timedelta(days=10),
            datetime.utcnow() - timedelta(days=5),
            datetime.utcnow() - timedelta(days=7),
        ]
    })
    hist = get_offline_features(entity_df)
    print(hist)

# ==================== CLI ====================
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python 170_feature_store.py [backfill|serve|test]")
        sys.exit(1)
    cmd = sys.argv[1]
    if cmd == "backfill":
        backfill_features()
    elif cmd == "serve":
        serve()
    elif cmd == "test":
        test()
    else:
        print("Unknown cmd")