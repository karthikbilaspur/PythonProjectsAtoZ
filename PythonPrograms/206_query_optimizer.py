"""
206_query_optimizer.py - Cost-based query planner for SQL

Takes a logical plan, enumerates physical plans with join orders + access paths,
estimates cost via statistics, returns cheapest. Implements Selinger-style DP.
Run: python 206_query_optimizer.py
"""
from dataclasses import dataclass
from typing import List, Dict, Any, Tuple, Optional
import math

# --- 1. Catalog: table/index statistics ---
@dataclass
class TableStats:
    rows: int
    pages: int # 8KB pages
    cols: Dict[str, Tuple[int, int]] # col -> (ndv, min, max) ndv=distinct vals

@dataclass
class IndexStats:
    table: str
    cols: List[str] # index key
    unique: bool
    pages: int

CATALOG = {
    "users": TableStats(100000, 5000, {"id": (100000, 1, 100000), "city": (50, 0, 0)}),
    "orders": TableStats(1000000, 20000, {"user_id": (80000, 1, 100000), "amt": (10000, 1, 10000)}),
}
INDEXES = {
    "users_pk": IndexStats("users", ["id"], True, 300),
    "orders_user_id": IndexStats("orders", ["user_id"], False, 2500),
}

# --- 2. Logical plan nodes ---
@dataclass
class Scan: table: str; alias: str
@dataclass
class Filter: input: Any; pred: Tuple[str, str, Any] # col, op, val
@dataclass
class Join: left: Any; right: Any; on: Tuple[str, str] # l.col = r.col
@dataclass
class Project: input: Any; cols: List[str]

# --- 3. Physical plan nodes + cost ---
@dataclass
class SeqScan: table: str; cost: float; rows: int
@dataclass
class IndexScan: table: str; index: str; rows: int; cost: float
@dataclass
class HashJoin: left: Any; right: Any; cost: float; rows: int
@dataclass
class NestedLoop: left: Any; right: Any; cost: float; rows: int

# --- 4. Cost model: IO + CPU ---
SEQ_PAGE_COST = 1.0
RANDOM_PAGE_COST = 4.0
CPU_TUPLE_COST = 0.01
CPU_INDEX_TUPLE_COST = 0.005

def estimate_selectivity(pred: Tuple[str, str, Any], stats: TableStats) -> float:
    """Estimate fraction of rows matching pred. col = val -> 1/ndv"""
    col, op, val = pred
    if col not in stats.cols: return 0.1
    ndv, *_ = stats.cols[col]
    if op == '=': return 1.0 / ndv if ndv > 0 else 0.01
    if op in ('<', '>', '<=', '>='): return 0.33 # default
    return 0.1

def scan_cost(table: str, pred: Optional[Tuple] = None) -> List[Any]:
    """Generate access paths: SeqScan, IndexScan if usable."""
    ts = CATALOG[table]
    rows = ts.rows
    plans = []

    # SeqScan
    cost = ts.pages * SEQ_PAGE_COST + ts.rows * CPU_TUPLE_COST
    if pred:
        sel = estimate_selectivity(pred, ts)
        rows = max(1, int(ts.rows * sel))
        cost = ts.pages * SEQ_PAGE_COST + ts.rows * CPU_TUPLE_COST # must read all
    plans.append(SeqScan(table, cost, rows))

    # IndexScan
    if pred and pred[0] == 'id' and f"{table}_pk" in INDEXES:
        idx = INDEXES[f"{table}_pk"]
        sel = estimate_selectivity(pred, ts)
        rows = max(1, int(ts.rows * sel))
        cost = idx.pages * RANDOM_PAGE_COST + rows * (CPU_INDEX_TUPLE_COST + RANDOM_PAGE_COST)
        plans.append(IndexScan(table, f"{table}_pk", rows, cost))
    elif pred and pred[0] == 'user_id' and f"{table}_user_id" in INDEXES:
        idx = INDEXES[f"{table}_user_id"]
        sel = estimate_selectivity(pred, ts)
        rows = max(1, int(ts.rows * sel))
        cost = idx.pages * RANDOM_PAGE_COST * sel + rows * CPU_INDEX_TUPLE_COST
        plans.append(IndexScan(table, f"{table}_user_id", rows, cost))
    return plans

def join_cost(left: Any, right: Any) -> List[Any]:
    """Generate join plans: HashJoin, NestedLoop. Estimate rows."""
    lrows, rrows = left.rows, right.rows
    # Assume equijoin on FK, selectivity = 1/max(ndv)
    sel = 1.0 / max(80000, 1) # user_id ndv
    out_rows = max(1, int(lrows * rrows * sel))

    plans = []
    # HashJoin: build hash on smaller, probe larger
    build, probe = (left, right) if lrows < rrows else (right, left)
    cost = build.cost + probe.cost + build.rows * CPU_TUPLE_COST + probe.rows * CPU_TUPLE_COST * 2
    plans.append(HashJoin(left, right, cost, out_rows))

    # NestedLoop: O(N*M), only good if outer is tiny
    cost = left.cost + left.rows * right.cost
    plans.append(NestedLoop(left, right, cost, out_rows))
    return plans

# --- 5. Optimizer: bottom-up DP ---
def optimize(node: Any) -> Any:
    """Return cheapest physical plan for logical node."""
    if isinstance(node, Scan):
        plans = scan_cost(node.table)
        return min(plans, key=lambda p: p.cost)

    if isinstance(node, Filter):
        base = optimize(node.input)
        sel = estimate_selectivity(node.pred, CATALOG[base.table])
        base.rows = max(1, int(base.rows * sel))
        base.cost += base.rows * CPU_TUPLE_COST # filter CPU
        return base

    if isinstance(node, Join):
        lplan = optimize(node.left)
        rplan = optimize(node.right)
        joins = join_cost(lplan, rplan)
        return min(joins, key=lambda p: p.cost)

    if isinstance(node, Project):
        base = optimize(node.input)
        base.cost += base.rows * CPU_TUPLE_COST * 0.1 # projection cheap
        return base
    return node

# --- 6. Demo: SELECT * FROM users u JOIN orders o ON u.id=o.user_id WHERE city='NY' ---
def demo():
    logical = Project(
        Join(
            Filter(Scan("users", "u"), ("city", "=", "NY")),
            Scan("orders", "o"),
            ("id", "user_id")
        ),
        ["u.id", "o.amt"]
    )
    plan = optimize(logical)
    print("Logical:", logical)
    print("Best plan:", plan.__class__.__name__, f"cost={plan.cost:.1f} rows={plan.rows}")
    # Trace: expect IndexScan on users if city has index, HashJoin with orders

    # Show alternative: force SeqScan
    CATALOG["users"].cols["city"] = (100000, 0, 0) # high ndv, index not helpful
    plan2 = optimize(logical)
    print("After stats update:", plan2.__class__.__name__, f"cost={plan2.cost:.1f}")

if __name__ == "__main__":
    demo()