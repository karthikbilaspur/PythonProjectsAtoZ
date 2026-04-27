"""
207_lsm_tree.py - Log-Structured Merge Tree like LevelDB/RocksDB

Write path: WAL -> MemTable. Flush MemTable -> L0 SSTable when full.
Read path: MemTable -> Imm -> L0...Ln. Compaction merges SSTables.
Run: python 207_lsm_tree.py
"""
import os, json, bisect, heapq
from typing import Optional, List, Tuple, Iterator, Dict
from dataclasses import dataclass

TOMBSTONE = b'__TOMBSTONE__' # delete marker

# --- 1. WAL: append-only log for crash recovery ---
class WAL:
    def __init__(self, path: str):
        self.f = open(path, 'ab', buffering=0) # unbuffered for durability
    def append(self, k: bytes, v: bytes):
        rec = json.dumps([k.decode(), v.decode()]).encode() + b'\n'
        self.f.write(rec) # fsync for real durability
    def close(self): self.f.close()

# --- 2. MemTable: sorted in-memory table ---
class MemTable:
    def __init__(self, max_size: int = 1000):
        self.data: Dict[bytes, bytes] = {} # use dict, keep sorted keys list
        self._keys: List[bytes] = [] # sorted keys for scan
        self.size = 0
        self.max_size = max_size

    def put(self, k: bytes, v: bytes):
        if k not in self.data:
            bisect.insort(self._keys, k)
        else:
            self.size -= len(self.data[k])
        self.data[k] = v
        self.size += len(k) + len(v)

    def get(self, k: bytes) -> Optional[bytes]:
        return self.data.get(k)

    def is_full(self) -> bool: return self.size >= self.max_size

    def iter(self) -> Iterator[Tuple[bytes, bytes]]:
        for k in self._keys: yield k, self.data[k]

# --- 3. SSTable: immutable sorted file ---
@dataclass
class SSTable:
    path: str
    level: int
    data: Dict[bytes, bytes] # loaded for demo; real impl mmaps + index
    min_key: bytes
    max_key: bytes

    @classmethod
    def from_memtable(cls, mem: MemTable, path: str, level: int = 0):
        data = dict(mem.iter())
        with open(path, 'w') as f:
            json.dump({k.decode(): v.decode() for k, v in data.items()}, f)
        keys = list(data.keys())
        return cls(path, level, data, min(keys), max(keys))

    def get(self, k: bytes) -> Optional[bytes]:
        if k < self.min_key or k > self.max_key: return None
        return self.data.get(k) # real impl: binary search index + block read

# --- 4. LSM Tree ---
class LSMTree:
    def __init__(self, dir: str):
        os.makedirs(dir, exist_ok=True)
        self.dir = dir
        self.wal = WAL(os.path.join(dir, 'wal.log'))
        self.mem = MemTable()
        self.imm: Optional[MemTable] = None # immutable, flushing
        self.levels: List[List[SSTable]] = [[] for _ in range(7)] # L0-L6
        self.seq = 0

    def put(self, key: str, val: Optional[str]):
        """Write: WAL -> MemTable. Flush if full."""
        k, v = key.encode(), TOMBSTONE if val is None else val.encode()
        self.wal.append(k, v)
        self.mem.put(k, v)
        if self.mem.is_full():
            self._flush_memtable()

    def get(self, key: str) -> Optional[str]:
        """Read: Mem -> Imm -> L0..Ln newest first. Stop at first found."""
        k = key.encode()
        # 1. Check MemTable
        v = self.mem.get(k)
        if v is not None: return None if v == TOMBSTONE else v.decode()
        # 2. Check Immutable
        if self.imm:
            v = self.imm.get(k)
            if v is not None: return None if v == TOMBSTONE else v.decode()
        # 3. Check L0 SSTables: newest->oldest, may overlap
        for sst in reversed(self.levels[0]):
            v = sst.get(k)
            if v is not None: return None if v == TOMBSTONE else v.decode()
        # 4. Check L1+ : no overlap, binary search levels
        for level in self.levels[1:]:
            for sst in level: # only one can contain key
                v = sst.get(k)
                if v is not None: return None if v == TOMBSTONE else v.decode()
        return None

    def _flush_memtable(self):
        """Flush MemTable -> L0 SSTable. Blocks writes briefly."""
        self.imm = self.mem
        self.mem = MemTable()
        self.wal.close()
        self.wal = WAL(os.path.join(self.dir, f'wal.{self.seq}.log'))

        # Write SSTable
        path = os.path.join(self.dir, f'L0_{self.seq}.sst')
        sst = SSTable.from_memtable(self.imm, path, 0)
        self.levels[0].append(sst)
        self.imm = None
        self.seq += 1
        self._maybe_compact()

    def _maybe_compact(self):
        """Simple compaction: if L0>4, merge all L0 -> L1."""
        if len(self.levels[0]) > 4:
            self._compact(0, 1)

    def _compact(self, l_from: int, l_to: int):
        """Merge all SSTables from l_from into new SSTable in l_to."""
        inputs = self.levels[l_from]
        if not inputs: return
        # Merge sorted iterators
        merged = {}
        iters = [sst.data.items() for sst in inputs + self.levels[l_to]]
        for k, v in heapq.merge(*iters, key=lambda x: x[0]):
            merged[k] = v # last write wins

        # Write new SSTable
        path = os.path.join(self.dir, f'L{l_to}_{self.seq}.sst')
        with open(path, 'w') as f:
            json.dump({k.decode(): v.decode() for k, v in merged.items()}, f)
        keys = list(merged.keys())
        new_sst = SSTable(path, l_to, merged, min(keys), max(keys))

        # Replace old files
        for sst in inputs + self.levels[l_to]: os.remove(sst.path)
        self.levels[l_from] = []
        self.levels[l_to] = [new_sst]
        print(f"Compacted L{l_from} -> L{l_to}, {len(merged)} keys")

# --- 5. Demo ---
def demo():
    db = LSMTree("./lsmdb")
    for i in range(2500): # trigger flushes + compaction
        db.put(f"key{i:04d}", f"val{i}")
    db.put("key0100", None) # delete
    db.put("key0100", "val100_v2") # overwrite

    print("key0100:", db.get("key0100")) # val100_v2
    print("key0500:", db.get("key0500")) # val500
    print("key9999:", db.get("key9999")) # None

    # Show levels
    for i, level in enumerate(db.levels):
        if level: print(f"L{i}: {len(level)} files, {sum(len(s.data) for s in level)} keys")

if __name__ == "__main__":
    demo()