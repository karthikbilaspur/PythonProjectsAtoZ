"""
185_wal_database.py - Write-Ahead Logging KV Store

Durability: Every put() writes to WAL first, fsync, then applies to data file.
On crash, replay WAL on startup to restore state. Uses JSON lines for simplicity.
Run: python 185_wal_database.py
"""
import os
import json
import struct
from typing import Dict, Optional

# WAL record format: [4-byte CRC][4-byte LEN][LEN bytes JSON]
# For brevity we skip CRC and use plain JSON lines + fsync
WAL_FILE = "store.wal"
DB_FILE = "store.db"

def _crc32(data: bytes) -> int:
    """Simple checksum. Real DBs use CRC32/ZigZag."""
    return sum(data) & 0xFFFFFFFF

class WAL:
    """Append-only log. Each entry = JSON line: {"op":"put","k":"key","v":"val"}"""
    def __init__(self, path: str):
        self.path = path
        self.fd = open(path, "ab", buffering=0) # unbuffered for immediate write

    def append(self, record: dict):
        """Write record + fsync to ensure durability before return."""
        line = json.dumps(record).encode() + b"\n"
        self.fd.write(line)
        self.fd.flush()
        os.fsync(self.fd.fileno()) # force to disk

    def replay(self) -> List[dict]:
        """Read all records from WAL for recovery."""
        if not os.path.exists(self.path): return []
        records = []
        with open(self.path, "rb") as f:
            for line in f:
                line = line.strip()
                if not line: continue
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    # Corrupt tail due to crash. Stop replay here.
                    break
        return records

    def truncate(self):
        """Called after successful checkpoint to DB."""
        self.fd.close()
        open(self.path, "wb").close() # clear file
        self.fd = open(self.path, "ab", buffering=0)

class KVStore:
    """Crash-safe KV store using WAL + single snapshot file."""
    def __init__(self):
        self.data: Dict[str, str] = {}
        self.wal = WAL(WAL_FILE)
        self._recover() # replay WAL on startup

    def _recover(self):
        """Step 1: Load last DB snapshot. Step 2: Replay WAL."""
        # 1. Load snapshot if exists
        if os.path.exists(DB_FILE):
            with open(DB_FILE, "r") as f:
                self.data = json.load(f)

        # 2. Replay WAL to catch up
        for rec in self.wal.replay():
            if rec["op"] == "put":
                self.data[rec["k"]] = rec["v"]
            elif rec["op"] == "del":
                self.data.pop(rec["k"], None)
        print(f"Recovered {len(self.data)} keys from WAL + snapshot")

    def _checkpoint(self):
        """Flush in-memory data to DB_FILE, then truncate WAL."""
        # Atomic write: write temp then rename
        tmp = DB_FILE + ".tmp"
        with open(tmp, "w") as f:
            json.dump(self.data, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, DB_FILE) # atomic on POSIX
        self.wal.truncate()
        print("Checkpoint complete, WAL truncated")

    def put(self, key: str, value: str):
        """WAL first, then apply. fsync in wal.append ensures durability."""
        self.wal.append({"op": "put", "k": key, "v": value})
        self.data[key] = value

    def get(self, key: str) -> Optional[str]:
        return self.data.get(key)

    def delete(self, key: str):
        self.wal.append({"op": "del", "k": key})
        self.data.pop(key, None)

    def close(self):
        """On clean shutdown, checkpoint so next startup is fast."""
        self._checkpoint()
        self.wal.fd.close()

# --- Demo: simulate crash recovery ---
if __name__ == "__main__":
    # Clean slate for demo
    for f in [WAL_FILE, DB_FILE]:
        if os.path.exists(f): os.remove(f)

    print("=== Session 1: write data ===")
    db = KVStore()
    db.put("user:1", "Alice")
    db.put("user:2", "Bob")
    db.put("counter", "2")
    print("Current state:", db.data)
    # Simulate crash: exit without close/checkpoint
    del db

    print("\n=== Session 2: recover after crash ===")
    db2 = KVStore() # replays WAL automatically
    print("Recovered state:", db2.data)
    db2.put("user:3", "Carol")
    db2.delete("user:1")
    print("After more ops:", db2.data)

    print("\n=== Clean shutdown with checkpoint ===")
    db2.close()

    print("\n=== Session 3: fast startup, no WAL replay needed ===")
    db3 = KVStore()
    print("Final state:", db3.data)