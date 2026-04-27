"""
202_consistent_hashing.py - Consistent Hashing for Sharding

Maps keys to nodes on a hash ring. Adding/removing nodes moves ~K/N keys.
Uses virtual nodes for balance. Like Cassandra, DynamoDB, Memcached clients.
Run: python 202_consistent_hashing.py
"""
import hashlib
import bisect
from typing import List, Dict, Any, Optional

class ConsistentHash:
    """
    Consistent hash ring with virtual nodes.
    O(log V) lookup, V = replicas * nodes.
    """
    def __init__(self, nodes: List[str] = None, replicas: int = 100):
        """
        replicas: virtual nodes per physical node. Higher = better balance.
        100-200 is typical. More replicas = more memory, slower init.
        """
        self.replicas = replicas
        self.ring: Dict[int, str] = {} # hash -> node
        self._sorted_keys: List[int] = [] # sorted hash list for bisect
        self.nodes: set = set()
        if nodes:
            for n in nodes:
                self.add_node(n)

    def _hash(self, key: str) -> int:
        """Hash to 128-bit int. MD5 is fast + uniform enough."""
        return int(hashlib.md5(key.encode('utf-8')).hexdigest(), 16)

    def add_node(self, node: str):
        """Add node + virtual replicas to ring. O(R log V)."""
        if node in self.nodes:
            return
        self.nodes.add(node)
        for i in range(self.replicas):
            vnode_key = f"{node}#{i}"
            h = self._hash(vnode_key)
            self.ring[h] = node
            bisect.insort(self._sorted_keys, h) # keep sorted

    def remove_node(self, node: str):
        """Remove node + replicas. O(R log V)."""
        if node not in self.nodes:
            return
        self.nodes.remove(node)
        for i in range(self.replicas):
            vnode_key = f"{node}#{i}"
            h = self._hash(vnode_key)
            if h in self.ring:
                del self.ring[h]
                idx = bisect.bisect_left(self._sorted_keys, h)
                if idx < len(self._sorted_keys) and self._sorted_keys[idx] == h:
                    self._sorted_keys.pop(idx)

    def get_node(self, key: str) -> Optional[str]:
        """
        Find node for key. Hash key, find next clockwise node.
        O(log V) via bisect. Empty ring -> None.
        """
        if not self.ring:
            return None
        h = self._hash(key)
        # Find first hash >= h
        idx = bisect.bisect_left(self._sorted_keys, h)
        # Wrap around: if past end, use first node
        if idx == len(self._sorted_keys):
            idx = 0
        return self.ring[self._sorted_keys[idx]]

    def get_nodes(self, key: str, count: int) -> List[str]:
        """Get N distinct nodes for replication, walking clockwise."""
        if not self.ring or count <= 0:
            return []
        h = self._hash(key)
        idx = bisect.bisect_left(self._sorted_keys, h)
        seen = []
        nodes_seen = set()
        for _ in range(len(self._sorted_keys)):
            if idx >= len(self._sorted_keys):
                idx = 0
            node = self.ring[self._sorted_keys[idx]]
            if node not in nodes_seen:
                seen.append(node)
                nodes_seen.add(node)
                if len(seen) == count:
                    break
            idx += 1
        return seen

    def stats(self) -> Dict[str, Any]:
        """Distribution stats for debugging."""
        return {
            "nodes": len(self.nodes),
            "replicas": self.replicas,
            "ring_size": len(self._sorted_keys),
            "node_list": sorted(self.nodes),
        }

# --- Demo: key movement + balance ---
def demo():
    print("=== Consistent Hashing Demo ===")
    ch = ConsistentHash(["nodeA", "nodeB", "nodeC"], replicas=100)
    keys = [f"user_{i}" for i in range(10000)]

    # 1. Initial distribution
    dist = defaultdict(int)
    for k in keys:
        dist[ch.get_node(k)] += 1
    print("Initial:", dict(dist), ch.stats())

    # 2. Add node: only ~1/4 keys should move
    before = {k: ch.get_node(k) for k in keys}
    ch.add_node("nodeD")
    moved = sum(1 for k in keys if ch.get_node(k)!= before[k])
    print(f"\nAdded nodeD: {moved}/{len(keys)} keys moved = {moved/len(keys):.1%}")
    dist = defaultdict(int)
    for k in keys: dist[ch.get_node(k)] += 1
    print("After add:", dict(dist))

    # 3. Remove node
    before = {k: ch.get_node(k) for k in keys}
    ch.remove_node("nodeB")
    moved = sum(1 for k in keys if ch.get_node(k)!= before[k])
    print(f"\nRemoved nodeB: {moved}/{len(keys)} keys moved = {moved/len(keys):.1%}")

    # 4. Replication: get 2 replicas per key
    reps = ch.get_nodes("user_42", 2)
    print(f"\nReplicas for user_42: {reps}")

    # 5. Check balance: std dev should be low with replicas=100
    counts = []
    for k in keys: counts.append(ch._hash(k))
    print(f"Ring size: {len(ch._sorted_keys)}, nodes: {ch.nodes}")

if __name__ == "__main__":
    from collections import defaultdict
    demo()