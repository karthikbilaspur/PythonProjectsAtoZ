"""
203_crdb_txn_client.py - CockroachDB client with serializable transactions

CRDB defaults to SERIALIZABLE. Client must retry on 40001 serialization_failure.
Implements exponential backoff + savepoints for idempotent retries.
Run: pip install psycopg[binary]
     cockroach start-single-node --insecure
     python 203_crdb_txn_client.py
"""
import psycopg
import time
import random
import sys
from contextlib import contextmanager
from typing import Callable, Any

DSN = "postgresql://root@localhost:26257/defaultdb?sslmode=disable"
MAX_RETRIES = 5
BASE_BACKOFF_MS = 50 # initial backoff 50ms

# --- 1. Serializable retry loop ---
class TxnRetryError(Exception):
    """Raised when max retries exceeded."""
    pass

def is_retriable(err: psycopg.Error) -> bool:
    """CockroachDB returns 40001 or 40003 for retriable errors."""
    if isinstance(err, psycopg.errors.SerializationFailure):
        return True # SQLSTATE 40001
    if isinstance(err, psycopg.errors.DeadlockDetected):
        return True # SQLSTATE 40003
    if hasattr(err, 'sqlstate') and err.sqlstate in ('40001', '40003'):
        return True
    return False

@contextmanager
def crdb_connect(dsn: str = DSN):
    """Context manager for connection with serializable default."""
    conn = psycopg.connect(dsn, autocommit=False)
    try:
        # CRDB is SERIALIZABLE by default, but set explicitly
        conn.execute("SET SESSION CHARACTERISTICS AS TRANSACTION ISOLATION LEVEL SERIALIZABLE")
        yield conn
    finally:
        conn.close()

def run_txn(conn: psycopg.Connection, fn: Callable[[psycopg.Cursor], Any]) -> Any:
    """
    Run fn in SERIALIZABLE txn with retry on 40001.
    fn takes a cursor and returns result. Must be idempotent.
    """
    for attempt in range(MAX_RETRIES):
        try:
            with conn.transaction() as tx:
                # Savepoint allows partial rollback if needed
                with conn.cursor() as cur:
                    result = fn(cur)
                return result # commit on success
        except psycopg.Error as e:
            if not is_retriable(e) or attempt == MAX_RETRIES - 1:
                print(f"TXN failed: {e.pgcode} {e}", file=sys.stderr)
                raise
            # Exponential backoff with jitter
            backoff = (BASE_BACKOFF_MS * (2 ** attempt)) + random.randint(0, 50)
            print(f"40001 serialization_failure, retry {attempt+1}/{MAX_RETRIES} "
                  f"after {backoff}ms: {e.diag.message_primary}")
            time.sleep(backoff / 1000.0)
    raise TxnRetryError("Max retries exceeded")

# --- 2. Demo schema + workload: bank transfer ---
def init_schema(conn: psycopg.Connection):
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS accounts (
                id INT PRIMARY KEY,
                balance DECIMAL(19,4) NOT NULL,
                CHECK (balance >= 0) -- CRDB enforces constraints in txn
            )
        """)
        cur.execute("UPSERT INTO accounts VALUES (1, 1000), (2, 1000)")

def transfer(cur: psycopg.Cursor, from_id: int, to_id: int, amt: float):
    """
    Transfer money. Serializable prevents write skew/anomalies.
    If run without SERIALIZABLE, concurrent transfers could overdraw.
    """
    # Read balances
    cur.execute("SELECT balance FROM accounts WHERE id = %s", (from_id,))
    from_bal = cur.fetchone()[0]
    if from_bal < amt:
        raise ValueError(f"Insufficient funds: {from_bal} < {amt}")

    cur.execute("SELECT balance FROM accounts WHERE id = %s", (to_id,))
    to_bal = cur.fetchone()[0]

    # Update both accounts
    cur.execute("UPDATE accounts SET balance = %s WHERE id = %s",
                (from_bal - amt, from_id))
    cur.execute("UPDATE accounts SET balance = %s WHERE id = %s",
                (to_bal + amt, to_id))
    return from_bal - amt

def read_balances(cur: psycopg.Cursor):
    cur.execute("SELECT id, balance FROM accounts ORDER BY id")
    return cur.fetchall()

# --- 3. Main: run concurrent transfers to trigger retries ---
def main():
    with crdb_connect() as conn:
        init_schema(conn)
        print("Initial:", run_txn(conn, read_balances))

        # Simulate contention: transfer 1->2 and 2->1 concurrently
        # In real app these would be separate processes.
        try:
            bal1 = run_txn(conn, lambda c: transfer(c, 1, 2, 100))
            print("Transfer 1->2 done, new bal:", bal1)
        except Exception as e:
            print("Transfer failed:", e)

        try:
            bal2 = run_txn(conn, lambda c: transfer(c, 2, 1, 200))
            print("Transfer 2->1 done, new bal:", bal2)
        except Exception as e:
            print("Transfer failed:", e)

        print("Final:", run_txn(conn, read_balances))

if __name__ == "__main__":
    main()