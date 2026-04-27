"""
208_vector_database.py - HNSW index for similarity search from scratch

HNSW: multi-layer graph. Layer 0 = all vectors, upper layers = sparser.
Search: enter top layer, greedy walk down. Insert: find neighbors per layer.
O(log N) search avg. Used in Weaviate, Qdrant, Vespa.
Run: pip install numpy
     python 208_vector_database.py
"""
import numpy as np
import random
import heapq
from typing import List, Tuple, Dict, Set
from dataclasses import dataclass, field

# --- 1. Distance ---
def l2_dist(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.linalg.norm(a - b))

# --- 2. Node ---
@dataclass
class Node:
    id: int
    vec: np.ndarray
    links: Dict[int, Set[int]] = field(default_factory=lambda: defaultdict(set))
    # links[layer] = set of neighbor ids

from collections import defaultdict

# --- 3. HNSW Index ---
class HNSW:
    def __init__(self, dim: int, M: int = 16, ef_construction: int = 200, ml: float = 1/np.log(2)):
        self.dim = dim
        self.M = M # max links per node per layer
        self.M0 = 2 * M # max links for layer 0
        self.ef_construction = ef_construction # beam size during build
        self.ml = ml # level multiplier
        self.nodes: Dict[int, Node] = {}
        self.enter_point: Optional[int] = None
        self.max_layer = -1
        self._id = 0

    def _rand_level(self) -> int:
        """Sample layer: P(level>=L) = exp(-L/ml). Higher ml = flatter."""
        return int(-math.log(random.random()) * self.ml)

    def _search_layer(self, q: np.ndarray, ep: List[Tuple[float, int]], ef: int, lc: int
                     ) -> List[Tuple[float, int]]:
        """Greedy search in layer lc. ep=entry points. Return ef nearest."""
        visited = {n for _, n in ep}
        candidates = list(ep) # min-heap by dist
        heapq.heapify(candidates)
        results = list(ep) # max-heap by dist, size<=ef
        heapq._heapify_max(results)

        while candidates:
            dist, curr = heapq.heappop(candidates)
            # If farthest in results is closer than closest candidate, stop
            if results and dist > results[0][0]:
                break
            node = self.nodes[curr]
            for nb in node.links.get(lc, []):
                if nb not in visited:
                    visited.add(nb)
                    d = l2_dist(q, self.nodes[nb].vec)
                    if len(results) < ef or d < results[0][0]:
                        heapq.heappush(candidates, (d, nb))
                        heapq.heappush(results, (d, nb))
                        if len(results) > ef:
                            heapq._heappop_max(results)
        return results

    def _select_neighbors(self, q: np.ndarray, candidates: List[Tuple[float, int]], M: int
                         ) -> List[int]:
        """Heuristic: pick diverse neighbors, not just closest. Simplifies to top-M."""
        candidates.sort() # by dist
        return [n for _, n in candidates[:M]]

    def add(self, vec: np.ndarray) -> int:
        """Insert vector. Find neighbors per layer, link bidirectionally."""
        node_id = self._id; self._id += 1
        node = Node(node_id, vec)
        self.nodes[node_id] = node
        level = self._rand_level()

        if self.enter_point is None:
            self.enter_point = node_id
            self.max_layer = level
            return node_id

        # 1. Find entry point: search top layers down to level+1
        curr = self.enter_point
        curr_dist = l2_dist(vec, self.nodes[curr].vec)
        for lc in range(self.max_layer, level, -1):
            curr_dist, curr = self._search_layer(vec, [(curr_dist, curr)], 1, lc)[0]

        # 2. Insert in layers level..0, connecting neighbors
        for lc in range(min(level, self.max_layer), -1, -1):
            neighbors = self._search_layer(vec, [(curr_dist, curr)], self.ef_construction, lc)
            M = self.M0 if lc == 0 else self.M
            selected = self._select_neighbors(vec, neighbors, M)
            # Bidirectional links
            for nb in selected:
                node.links[lc].add(nb)
                self.nodes[nb].links[lc].add(node_id)
                # Prune neighbor if too many links
                if len(self.nodes[nb].links[lc]) > M:
                    self._prune(nb, lc, M)
            if neighbors: curr_dist, curr = neighbors[0]

        # Update enter point if new top layer
        if level > self.max_layer:
            self.max_layer = level
            self.enter_point = node_id
        return node_id

    def _prune(self, nid: int, lc: int, M: int):
        """Keep M closest neighbors for node nid at layer lc."""
        node = self.nodes[nid]
        dists = [(l2_dist(node.vec, self.nodes[nb].vec), nb) for nb in node.links[lc]]
        keep = {nb for _, nb in heapq.nsmallest(M, dists)}
        # Remove links not in keep
        for nb in node.links[lc] - keep:
            self.nodes[nb].links[lc].discard(nid)
        node.links[lc] = keep

    def search(self, q: np.ndarray, k: int, ef: int = 50) -> List[Tuple[int, float]]:
        """KNN search. ef>k for better recall. Returns [(id, dist)]."""
        if self.enter_point is None: return []
        curr = self.enter_point
        curr_dist = l2_dist(q, self.nodes[curr].vec)
        # 1. Greedy from top to layer 1
        for lc in range(self.max_layer, 0, -1):
            curr_dist, curr = self._search_layer(q, [(curr_dist, curr)], 1, lc)[0]
        # 2. Beam search at layer 0
        res = self._search_layer(q, [(curr_dist, curr)], ef, 0)
        res.sort()
        return [(nid, dist) for dist, nid in res[:k]]

# --- 4. Demo ---
def demo():
    import math
    dim = 128
    rng = np.random.default_rng(0)
    db = HNSW(dim, M=16, ef_construction=100)
    # Insert 10k vectors
    data = rng.random((10000, dim)).astype(np.float32)
    for i, v in enumerate(data):
        db.add(v)
        if i % 2000 == 0: print(f"Inserted {i}")

    # Query
    q = rng.random(dim).astype(np.float32)
    # Brute force top1
    bf_dist = np.min(np.linalg.norm(data - q, axis=1))
    # HNSW top1
    res = db.search(q, k=5, ef=50)
    print(f"Brute force best dist: {bf_dist:.4f}")
    print(f"HNSW top5: {[(i, f'{d:.4f}') for i, d in res]}")
    print(f"Recall@1: {abs(res[0][1] - bf_dist) < 1e-3}")
    print(f"Layers: {db.max_layer+1}, Nodes: {len(db.nodes)}")

if __name__ == "__main__":
    demo()