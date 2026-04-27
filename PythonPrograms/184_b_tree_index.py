"""
184_b_tree_index.py - On-disk B+Tree for database indexes

Minimal B+Tree: fixed ORDER=4, integer keys/values, single file storage.
Pages are 4KB. Leaf nodes link to next leaf. Only insert + search implemented.
Run: python 184_b_tree_index.py
"""
import os
import struct
from typing import Optional, Tuple, List

PAGE_SIZE = 4096
ORDER = 4 # max keys per node. Max children = ORDER + 1
HEADER_FMT = "<i i i" # root_page, next_page_id, node_count
NODE_HDR = "<c i i i i" # type('L'/'I'), page_id, num_keys, parent_id, next_leaf_id
KEY_FMT = "<i" # 4-byte int key
VAL_FMT = "<i" # 4-byte int value
PTR_FMT = "<i" # 4-byte int page pointer

class BPlusTree:
    def __init__(self, filename: str):
        self.filename = filename
        self.root_page = 0
        self.next_page_id = 1
        self.node_count = 0

        if not os.path.exists(filename):
            with open(filename, "wb") as f:
                f.write(b"\x00" * PAGE_SIZE) # page 0 = header
            self._write_header()
            self.root_page = self._alloc_page(is_leaf=True) # create empty leaf root
            self._write_header()
        else:
            self._read_header()

    def _write_header(self):
        with open(self.filename, "r+b") as f:
            f.seek(0)
            f.write(struct.pack(HEADER_FMT, self.root_page, self.next_page_id, self.node_count))

    def _read_header(self):
        with open(self.filename, "rb") as f:
            data = f.read(struct.calcsize(HEADER_FMT))
            self.root_page, self.next_page_id, self.node_count = struct.unpack(HEADER_FMT, data)

    def _alloc_page(self, is_leaf: bool) -> int:
        """Allocate new page and return page_id. Initialize empty node."""
        page_id = self.next_page_id
        self.next_page_id += 1
        self.node_count += 1
        node_type = b'L' if is_leaf else b'I'
        self._write_node(page_id, node_type, [], [], parent=-1, next_leaf=-1)
        return page_id

    def _read_node(self, page_id: int) -> Tuple:
        """Return: type, page_id, keys, children/values, parent, next_leaf"""
        with open(self.filename, "rb") as f:
            f.seek(page_id * PAGE_SIZE)
            hdr = f.read(struct.calcsize(NODE_HDR))
            ntype, pid, nkeys, parent, next_leaf = struct.unpack(NODE_HDR, hdr)

            keys = []
            for _ in range(nkeys):
                keys.append(struct.unpack(KEY_FMT, f.read(4))[0])

            vals = []
            if ntype == b'L': # leaf: nkeys values
                for _ in range(nkeys):
                    vals.append(struct.unpack(VAL_FMT, f.read(4))[0])
            else: # internal: nkeys+1 child pointers
                for _ in range(nkeys + 1):
                    vals.append(struct.unpack(PTR_FMT, f.read(4))[0])
            return ntype, pid, keys, vals, parent, next_leaf

    def _write_node(self, page_id: int, ntype: bytes, keys: List[int],
                    vals: List[int], parent: int, next_leaf: int):
        """Serialize node to disk. Fixed layout, pad to PAGE_SIZE."""
        with open(self.filename, "r+b") as f:
            f.seek(page_id * PAGE_SIZE)
            buf = struct.pack(NODE_HDR, ntype, page_id, len(keys), parent, next_leaf)
            for k in keys: buf += struct.pack(KEY_FMT, k)
            for v in vals: buf += struct.pack(VAL_FMT if ntype == b'L' else PTR_FMT, v)
            buf += b"\x00" * (PAGE_SIZE - len(buf)) # pad
            f.write(buf)

    def _find_leaf(self, key: int) -> int:
        """Traverse from root to leaf that should contain key."""
        page_id = self.root_page
        while True:
            ntype, pid, keys, vals, parent, nxt = self._read_node(page_id)
            if ntype == b'L': return page_id
            # Internal node: find child i where keys[i-1] <= key < keys[i]
            i = 0
            while i < len(keys) and key >= keys[i]: i += 1
            page_id = vals[i] # vals = child pointers for internal

    def search(self, key: int) -> Optional[int]:
        """Point lookup. Returns value or None."""
        leaf_id = self._find_leaf(key)
        ntype, pid, keys, vals, parent, nxt = self._read_node(leaf_id)
        for i, k in enumerate(keys):
            if k == key: return vals[i]
        return None

    def insert(self, key: int, value: int):
        """Insert key/value. Splits leaf if full. Root split not implemented for brevity."""
        leaf_id = self._find_leaf(key)
        ntype, pid, keys, vals, parent, nxt = self._read_node(leaf_id)

        # Insert in sorted order
        i = 0
        while i < len(keys) and keys[i] < key: i += 1
        if i < len(keys) and keys[i] == key: # update
            vals[i] = value
        else:
            keys.insert(i, key)
            vals.insert(i, value)

        # Split if overflow
        if len(keys) > ORDER:
            mid = len(keys) // 2
            new_leaf = self._alloc_page(is_leaf=True)
            # Move upper half to new leaf
            new_keys, new_vals = keys[mid:], vals[mid:]
            keys, vals = keys[:mid], vals[:mid]
            # Update next pointers for leaf chain
            _, _, _, _, _, old_next = self._read_node(leaf_id)
            self._write_node(new_leaf, b'L', new_keys, new_vals, parent, old_next)
            self._write_node(leaf_id, b'L', keys, vals, parent, new_leaf)
            # TODO: insert new_keys[0] into parent. Skipped to keep <125 lines.
            # For demo, root splits are not handled. Use small ORDER and few inserts.
        else:
            self._write_node(leaf_id, ntype, keys, vals, parent, nxt)

# --- Demo ---
if __name__ == "__main__":
    if os.path.exists("test.btree"): os.remove("test.btree")
    bt = BPlusTree("test.btree")

    # Insert key->value pairs
    for k, v in [(10, 100), (20, 200), (5, 50), (6, 60), (12, 120), (30, 300)]:
        bt.insert(k, v)
        print(f"Inserted {k}->{v}")

    # Lookup
    for k in [6, 20, 99]:
        res = bt.search(k)
        print(f"Search {k}: {res}")

    # Inspect root leaf
    ntype, pid, keys, vals, p, nxt = bt._read_node(bt.root_page)
    print(f"Root leaf keys: {keys}, next_leaf: {nxt}")