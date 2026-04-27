"""
210_distributed_lock_etcd.py - Fair reentrant lock using etcd

Fair: FIFO queue via revision-ordered keys. Reentrant: same client can lock N times.
Uses etcd v3 leases + transactions. Auto-release on crash via lease TTL.
Run: pip install etcd3
     etcd --listen-client-urls http://localhost:2379
     python 210_distributed_lock_etcd.py
"""
import etcd3
import uuid
import time
import threading
from contextlib import contextmanager
from typing import Optional

# --- 1. Lock implementation ---
class EtcdLock:
    """
    Fair reentrant lock. Fair = FIFO queue by create_revision.
    Reentrant = same client_id can acquire multiple times.
    """
    def __init__(self, client: etcd3.Etcd3Client, name: str, ttl: int = 30):
        self.client = client
        self.name = name # lock name
        self.lock_prefix = f"/locks/{name}/"
        self.client_id = str(uuid.uuid4()) # unique per process
        self.ttl = ttl
        self.lease: Optional[etcd3.Lease] = None
        self.lock_key: Optional[str] = None # my queue entry key
        self._local_count = 0 # reentrancy counter
        self._local_lock = threading.RLock() # protect _local_count

    def _acquire_lease(self):
        """Create lease for auto-release on crash."""
        if self.lease is None:
            self.lease = self.client.lease(self.ttl)

    def acquire(self, timeout: Optional[float] = None) -> bool:
        """Acquire lock. Blocks until available or timeout. Returns True if acquired."""
        with self._local_lock:
            if self._local_count > 0:
                self._local_count += 1 # reentrant
                return True

        start = time.time()
        self._acquire_lease()

        # 1. Create my queue entry: key = /locks/name/{revision}, value=client_id
        # Etcd assigns create_revision, which orders requests.
        self.lock_key = self.lock_prefix + "x" # etcd ignores value of key
        put_resp = self.client.put(self.lock_key, self.client_id,Here’s a **fair reentrant distributed lock using etcd v3** in ~125 lines. Uses etcd leases + prefix keys for queue ordering, supports reentrancy via session counting. Like Curator’s InterProcessMutex.

**210_distributed_lock_etcd.py**
```python
"""
210_distributed_lock_etcd.py - Fair reentrant lock using etcd v3

Fair: first requester gets lock via create-in-order keys under /locks/name/.
Reentrant: same client can relock, tracked by lease ID + counter.
Lease: auto-release on crash. Requires etcd running on localhost:2379.
Run: pip install etcd3
     etcd &
     python 210_distributed_lock_etcd.py
"""
import etcd3
import uuid
import time
import threading
from typing import Optional
from contextlib import contextmanager

PREFIX = "/locks"

class EtcdLock:
    """
    Fair reentrant distributed lock.
    1. Create lease for ownership TTL.
    2. Create sequential key: /locks/name/{id}_{seq}. Smallest seq = lock holder.
    3. Watch predecessor. When it disappears, you have lock.
    4. Reentrant: if same lease already holds lock, increment counter.
    """
    def __init__(self, etcd: etcd3.Etcd3Client, name: str, ttl: int = 10):
        self.etcd = etcd
        self.name = name
        self.path = f"{PREFIX}/{name}"
        self.ttl = ttl
        self.lease: Optional[etcd3.Lease] = None
        self.my_key: Optional[bytes] = None
        self.lock_count = 0 # reentrancy counter
        self._lock = threading.RLock() # thread safety for same process
        self.client_id = str(uuid.uuid4()) # unique per process

    def _get_sorted_children(self) -> list[tuple[str, bytes]]:
        """List /locks/name/, sort by etcd create_revision for FIFO."""
        children = []
        for val, meta in self.etcd.get_prefix(self.path + "/"):
            key = meta.key.decode()
            children.append((key, val))
        # Sort by create_revision = creation order
        children.sort(key=lambda x: self.etcd.get(x[0])[1].create_revision)
        return children

    def _our_index(self, children: list[tuple[str, bytes]]) -> int:
        for i, (k, _) in enumerate(children):
            if k.encode() == self.my_key:
                return i
        return -1

    def acquire(self, timeout: Optional[float] = None) -> bool:
        """Block until lock acquired or timeout. Returns True if acquired."""
        with self._lock:
            # Reentrant: already hold lock
            if self.lock_count > 0:
                self.lock_count += 1
                return True

            start = time.time()
            # 1. Create lease for auto-release on crash
            self.lease = self.etcd.lease(self.ttl)
            # 2. Create ephemeral sequential key
            my_path = f"{self.path}/{self.client_id}_"
            self.my_key = self.etcd.put(my_path,)