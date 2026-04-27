#!/usr/bin/env python3
import z3
from z3 import Int, Real, Bool, BitVec, Array, String, Solver, Optimize, sat, unsat
from typing import List, Dict, Tuple
import time

def demo_basic():
    """x + y = 10, x > y, x,y int. Find model."""
    print("=== Demo 1: Linear integer arithmetic ===")
    x, y = Int('x'), Int('y')
    s = Solver()
    s.add(x + y == 10, x > y, x >= 0, y >= 0)
    if s.check() == sat:
        m = s.model()
        print(f"x={m[x]} y={m[y]}") # x=6 y=4 etc
    else:
        print("UNSAT")

def demo_nqueens(n=8):
    """N-Queens: n queens, no two attack."""
    print(f"\n=== Demo 2: {n}-Queens ===")
    Q = [Int(f'q{i}') for i in range(n)] # q[i] = column of queen in row i
    s = Solver()
    # Domain 0..n-1
    for i in range(n):
        s.add(Q[i] >= 0, Q[i] < n)
    # All different columns
    s.add(z3.Distinct(Q))
    # No diagonal attacks: |qi - qj|!= |i - j|
    for i in range(n):
        for j in range(i+1, n):
            s.add(z3.Abs(Q[i] - Q[j])!= j - i)
    start = time.time()
    if s.check() == sat:
        m = s.model()
        board = ['.'*n for _ in range(n)]
        for i in range(n):
            col = m[Q[i]].as_long()
            board[i] = '.'*col + 'Q' + '.'*(n-col-1)
        for row in board: print(row)
        print(f"Solved in {time.time()-start:.3f}s")
    else:
        print("No solution")

def demo_sudoku():
    """Sudoku with BitVec[4] for 1..9, or Int."""
    print("\n=== Demo 3: Sudoku ===")
    X = [[Int(f'x_{r}_{c}') for c in range(9)] for r in range(9)]
    s = Solver()
    # Domain 1..9
    for r in range(9):
        for c in range(9):
            s.add(X[r][c] >= 1, X[r][c] <= 9)
    # Rows, cols all distinct
    for i in range(9):
        s.add(z3.Distinct([X[i][j] for j in range(9)])) # row
        s.add(z3.Distinct([X[j][i] for j in range(9)])) # col
    # 3x3 boxes
    for br in range(3):
        for bc in range(3):
            box = [X[br*3+i][bc*3+j] for i in range(3) for j in range(3)]
            s.add(z3.Distinct(box))
    # Clues
    clues = [
        (0,0,5),(0,1,3),(0,4,7),
        (1,0,6),(1,3,1),(1,4,9),(1,5,5),
        (2,1,9),(2,2,8),(2,7,6),
        (3,0,8),(3,4,6),(3,8,3),
        (4,0,4),(4,3,8),(4,5,3),(4,8,1),
        (5,0,7),(5,4,2),(5,8,6),
        (6,1,6),(6,6,2),(6,7,8),
        (7,3,4),(7,4,1),(7,5,9),(7,8,5),
        (8,4,8),(8,7,9),
    ]
    for r,c,v in clues: s.add(X[r][c] == v)

    start = time.time()
    if s.check() == sat:
        m = s.model()
        for r in range(9):
            print([m[X[r][c]].as_long() for c in range(9)])
        print(f"Solved in {time.time()-start:.3f}s")
    else:
        print("UNSAT")

def demo_optimize():
    """Job shop: minimize makespan. SMT + optimization."""
    print("\n=== Demo 4: Optimization ===")
    # 2 jobs, 2 machines. Job1: M0(3) -> M1(2). Job2: M1(2) -> M0(4)
    # Vars: start times
    s1_m0, s1_m1 = Int('s1_m0'), Int('s1_m1')
    s2_m1, s2_m0 = Int('s2_m1'), Int('s2_m0')
    opt = Optimize()
    # Precedence
    opt.add(s1_m1 >= s1_m0 + 3) # job1: m0 then m1
    opt.add(s2_m0 >= s2_m1 + 2) # job2: m1 then m0
    # Resource: m0 tasks don't overlap
    opt.add(z3.Or(s1_m0 >= s2_m0 + 4, s2_m0 >= s1_m0 + 3))
    # Resource: m1 tasks don't overlap
    opt.add(z3.Or(s1_m1 >= s2_m1 + 2, s2_m1 >= s1_m1 + 2))
    # Non-negative
    for v in [s1_m0,s1_m1,s2_m0,s2_m1]: opt.add(v >= 0)
    # Minimize makespan
    makespan = Int('makespan')
    opt.add(makespan >= s1_m1 + 2)
    opt.add(makespan >= s2_m0 + 4)
    h = opt.minimize(makespan)
    if opt.check() == sat:
        m = opt.model()
        print(f"Optimal makespan: {m[makespan]}")
        print(f"J1: M0@{m[s1_m0]} M1@{m[s1_m1]}")
        print(f"J2: M1@{m[s2_m1]} M0@{m[s2_m0]}")
    else:
        print("UNSAT")

def demo_bitvec_crypto():
    """Bitvectors: CRC, hash properties. Verify X^0x5B!= X for 32-bit X!= 0."""
    print("\n=== Demo 5: Bitvectors ===")
    X = BitVec('X', 32)
    s = Solver()
    s.add(X!= 0)
    s.add(X ^ 0x5B == X) # find X where XOR 0x5B is identity
    if s.check() == sat:
        print("Found counterexample:", s.model())
    else:
        print("UNSAT: XOR 0x5B changes all non-zero 32-bit values")

def demo_array():
    """Arrays: symbolic memory. Verify a[i]:=v; a[i]==v."""
    print("\n=== Demo 6: Arrays ===")
    A = Array('A', Int(), Int()) # int -> int
    i, v = Int('i'), Int('v')
    s = Solver()
    A1 = z3.Store(A, i, v) # A1 = A with A[i]=v
    s.add(z3.Select(A1, i)!= v) # assert A1[i]!= v
    if s.check() == unsat:
        print("PROVED: Store/Select axiom holds")
    else:
        print("Counterexample:", s.model())

def demo_strings():
    """Strings: check regex, contains."""
    print("\n=== Demo 7: Strings ===")
    S = String('S')
    s = Solver()
    s.add(z3.Length(S) == 5)
    s.add(z3.Contains(S, z3.StringVal("ab")))
    s.add(z3.PrefixOf(z3.StringVal("x"), S))
    if s.check() == sat:
        m = s.model()
        print(f"Found S={m[S]}") # e.g. "xab12"
    else:
        print("UNSAT")

def demo_unsat_core():
    """Get unsat core: which constraints conflict."""
    print("\n=== Demo 8: Unsat core ===")
    x = Int('x')
    s = Solver()
    s.set(unsat_core=True)
    s.assert_and_track(x > 10, 'p1')
    s.assert_and_track(x < 0, 'p2')
    s.assert_and_track(x > 5, 'p3')
    if s.check() == unsat:
        print("Core:", s.unsat_core()) # [p1, p2]

if __name__ == "__main__":
    demo_basic()
    demo_nqueens(8)
    demo_sudoku()
    demo_optimize()
    demo_bitvec_crypto()
    demo_array()
    demo_strings()
    demo_unsat_core()