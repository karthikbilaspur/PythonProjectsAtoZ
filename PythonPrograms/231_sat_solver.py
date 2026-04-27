#!/usr/bin/env python3
from typing import List, Dict, Set, Optional, Tuple
import time
from collections import defaultdict, deque
import heapq

Lit = int # var*2 for positive, var*2+1 for negative
Var = int
Clause = List[Lit]

def var(lit: Lit) -> Var: return lit >> 1
def neg(lit: Lit) -> Lit: return lit ^ 1
def sign(lit: Lit) -> bool: return (lit & 1) == 0

class Solver:
    def __init__(self):
        self.n_vars = 0
        self.clauses: List[Clause] = []
        self.learnts: List[Clause] = []
        self.watches: Dict[Lit, List[int]] = defaultdict(list) # lit -> clause_idx
        self.assigns: List[Optional[bool]] = [] # var -> bool/None
        self.level: List[int] = [] # var -> decision level
        self.reason: List[Optional[int]] = [] # var -> clause_idx or None
        self.trail: List[Lit] = [] # assignment order
        self.trail_lim: List[int] = [] # level boundaries in trail
        self.qhead = 0
        self.conflicts = 0
        self.decisions = 0
        self.propagations = 0
        self.vsids: List[float] = [] # activity
        self.vsids_inc = 1.0
        self.vsids_decay = 0.95

    def new_var(self) -> Var:
        v = self.n_vars
        self.n_vars += 1
        self.assigns.append(None)
        self.level.append(-1)
        self.reason.append(None)
        self.vsids.append(0.0)
        return v

    def add_clause(self, cls: Clause):
        # Remove duplicates, check tautology
        seen = set()
        j = 0
        for lit in cls:
            if neg(lit) in seen: return # tautology
            if lit not in seen:
                seen.add(lit)
                cls[j] = lit
                j += 1
        cls = cls[:j]
        if not cls: raise ValueError("Empty clause")
        if len(cls) == 1:
            self.enqueue(cls[0], -1, None)
        else:
            ci = len(self.clauses)
            self.clauses.append(cls)
            self.watches[cls[0]].append(ci)
            self.watches[cls[1]].append(ci)

    def enqueue(self, lit: Lit, level: int, reason: Optional[int]) -> bool:
        v = var(lit)
        if self.assigns[v] is not None:
            return self.assigns[v] == sign(lit)
        self.assigns[v] = sign(lit)
        self.level[v] = level
        self.reason[v] = reason
        self.trail.append(lit)
        return True

    def propagate(self) -> Optional[int]:
        while self.qhead < len(self.trail):
            p = self.trail[self.qhead]
            self.qhead += 1
            self.propagations += 1
            # Check clauses watching!p
            watch_list = self.watches[neg(p)]
            i = j = 0
            while i < len(watch_list):
                ci = watch_list[i]
                cl = self.clauses[ci] if ci < len(self.clauses) else self.learnts[ci - len(self.clauses)]
                # Make sure p is cl[1]
                if cl[0] == neg(p):
                    cl[0], cl[1] = cl[1], cl[0]
                if self.assigns[var(cl[0])] == sign(cl[0]):
                    watch_list[j] = ci; j += 1; i += 1; continue # satisfied
                # Find new watch
                found = False
                for k in range(2, len(cl)):
                    if self.assigns[var(cl[k])]!= (not sign(cl[k])):
                        cl[1], cl[k] = cl[k], cl[1]
                        self.watches[cl[1]].append(ci)
                        found = True
                        break
                if not found:
                    watch_list[j] = ci; j += 1
                    # Unit or conflict
                    if self.assigns[var(cl[0])] is None:
                        if not self.enqueue(cl[0], len(self.trail_lim), ci):
                            return ci
                    elif self.assigns[var(cl[0])]!= sign(cl[0]):
                        return ci # conflict
                i += 1
            watch_list[j:] = []
        return None

    def analyze(self, confl: int) -> Tuple[Clause, int]:
        # CDCL: learn 1UIP clause
        seen = set()
        out_learnt = []
        count = 0
        p = None
        cl = self.clauses[confl] if confl < len(self.clauses) else self.learnts[confl - len(self.clauses)]
        for lit in cl:
            seen.add(var(lit))
        for i in range(len(self.trail) - 1, -1, -1):
            p = self.trail[i]
            v = var(p)
            if v not in seen: continue
            seen.remove(v)
            if self.reason[v] is None:
                out_learnt.append(neg(p))
            else:
                rc = self.reason[v]
                rcl = self.clauses[rc] if rc < len(self.clauses) else self.learnts[rc - len(self.clauses)]
                for q in rcl:
                    if var(q)!= v: seen.add(var(q))
            count = sum(1 for v in seen if self.level[v] == len(self.trail_lim))
            if count == 1: break
        # Find backtrack level
        bt_level = 0
        for lit in out_learnt[1:]:
            bt_level = max(bt_level, self.level[var(lit)])
        return out_learnt, bt_level

    def backtrack(self, level: int):
        while len(self.trail_lim) > level:
            c = self.trail_lim.pop()
            for i in range(c, len(self.trail)):
                v = var(self.trail[i])
                self.assigns[v] = None
                self.level[v] = -1
                self.reason[v] = None
            self.trail = self.trail[:c]
        self.qhead = len(self.trail)

    def pick_branch(self) -> Optional[Lit]:
        # VSIDS: pick unassigned var with max activity
        best_v, best_act = -1, -1.0
        for v in range(self.n_vars):
            if self.assigns[v] is None and self.vsids[v] > best_act:
                best_v, best_act = v, self.vsids[v]
        if best_v == -1: return None
        return best_v * 2 # positive phase

    def vsids_decay_activity(self):
        self.vsids_inc *= 1 / self.vsids_decay

    def vsids_bump(self, v: Var):
        self.vsids[v] += self.vsids_inc
        if self.vsids[v] > 1e100: # rescale
            for i in range(self.n_vars): self.vsids[i] *= 1e-100
            self.vsids_inc *= 1e-100

    def search(self, max_conflicts: int = 100000) -> Optional[List[bool]]:
        while True:
            confl = self.propagate()
            if confl is None:
                # No conflict
                if len(self.trail) == self.n_vars:
                    return self.assigns[:] # SAT
                # Decide
                self.decisions += 1
                next_lit = self.pick_branch()
                if next_lit is None: return self.assigns[:] # SAT
                self.trail_lim.append(len(self.trail))
                self.enqueue(next_lit, len(self.trail_lim), None)
            else:
                # Conflict
                self.conflicts += 1
                if len(self.trail_lim) == 0: return None # UNSAT
                learnt, bt_level = self.analyze(confl)
                self.backtrack(bt_level)
                if len(learnt) == 1:
                    self.enqueue(learnt[0], 0, None)
                else:
                    li = len(self.learnts) + len(self.clauses)
                    self.learnts.append(learnt)
                    self.watches[learnt[0]].append(li)
                    self.watches[learnt[1]].append(li)
                    self.enqueue(learnt[0], bt_level, li)
                # Bump VSIDS
                for lit in learnt: self.vsids_bump(var(lit))
                self.vsids_decay_activity()
                if self.conflicts >= max_conflicts: return None

    def solve(self, assumptions: List[Lit] = None) -> Optional[Dict[Var, bool]]:
        if assumptions:
            self.trail_lim.append(len(self.trail))
            for a in assumptions:
                if not self.enqueue(a, len(self.trail_lim), None): return None
        res = self.search()
        if res is None: return None
        return {i: res[i] for i in range(self.n_vars) if res[i] is not None}

# 2. DIMACS parser
def parse_dimacs(path: str) -> Solver:
    s = Solver()
    with open(path) as f:
        for line in f:
            if line.startswith('c') or not line.strip(): continue
            if line.startswith('p cnf'):
                n_vars = int(line.split()[2])
                for _ in range(n_vars): s.new_var()
            else:
                lits = [int(x) for x in line.split()]
                cls = []
                for x in lits:
                    if x == 0: break
                    v = abs(x) - 1
                    lit = v * 2 if x > 0 else v * 2 + 1
                    cls.append(lit)
                if cls: s.add_clause(cls)
    return s

# 3. Sudoku encoder
def sudoku_clauses(grid: List[List[int]]) -> Tuple[Solver, Dict[Tuple[int,int,int], Var]]:
    s = Solver()
    vmap: Dict[Tuple[int,int,int], Var] = {}
    def V(r,c,d): # var for row r col c digit d
        if (r,c,d) not in vmap:
            vmap[(r,c,d)] = s.new_var()
        return vmap[(r,c,d)]
    def P(v): return v * 2
    def N(v): return v * 2 + 1

    # Each cell has at least one digit
    for r in range(9):
        for c in range(9):
            s.add_clause([P(V(r,c,d)) for d in range(1,10)])
            # At most one
            for d1 in range(1,10):
                for d2 in range(d1+1,10):
                    s.add_clause([N(V(r,c,d1)), N(V(r,c,d2))])

    # Row, col, box constraints: each digit once
    for d in range(1,10):
        for r in range(9):
            s.add_clause([P(V(r,c,d)) for c in range(9)]) # row
        for c in range(9):
            s.add_clause([P(V(r,c,d)) for r in range(9)]) # col
        for br in range(3):
            for bc in range(3):
                s.add_clause([P(V(br*3+i, bc*3+j, d)) for i in range(3) for j in range(3)])

    # Clues
    for r in range(9):
        for c in range(9):
            if grid[r][c]!= 0:
                s.add_clause([P(V(r,c,grid[r][c]))])
    return s, vmap

def solve_sudoku(grid: List[List[int]]) -> Optional[List[List[int]]]:
    s, vmap = sudoku_clauses(grid)
    start = time.time()
    model = s.solve()
    dt = time.time() - start
    if not model: return None
    res = [[0]*9 for _ in range(9)]
    for r in range(9):
        for c in range(9):
            for d in range(1,10):
                if model.get(vmap[(r,c,d)], False):
                    res[r][c] = d
    print(f"Sudoku solved in {dt:.3f}s conflicts={s.conflicts} decisions={s.decisions}")
    return res

# 4. Demo
def demo():
    print("=== Demo 1: (a|b)&(!a|!b)&(!a|b) ===")
    s = Solver()
    a, b = s.new_var(), s.new_var()
    s.add_clause([a*2, b*2]) # a | b
    s.add_clause([a*2+1, b*2+1]) #!a |!b
    s.add_clause([a*2+1, b*2]) #!a | b
    model = s.solve()
    print("SAT" if model else "UNSAT", model)
    print(f"Stats: props={s.propagations} dec={s.decisions} confl={s.conflicts}")

    print("\n=== Demo 2: Sudoku ===")
    grid = [
        [5,3,0,0,7,0,0,0,0],
        [6,0,0,1,9,5,0,0,0],
        [0,9,8,0,0,0,0,6,0],
        [8,0,0,0,6,0,0,0,3],
        [4,0,0,8,0,3,0,0,1],
        [7,0,0,0,2,0,0,0,6],
        [0,6,0,0,2,8,0],
        [0,0,0,4,1,9,0,0,5],
        [0,0,8,0,0,7,9],
    ]
    sol = solve_sudoku(grid)
    for row in sol: print(row)

if __name__ == "__main__":
    if len(sys.argv) > 1: # DIMACS file
        s = parse_dimacs(sys.argv[1])
        start = time.time()
        model = s.solve()
        dt = time.time() - start
        print("SAT" if model else "UNSAT", f"time={dt:.3f}s confl={s.conflicts}")
    else:
        demo()