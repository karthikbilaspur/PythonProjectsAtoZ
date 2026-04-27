#!/usr/bin/env python3
from dataclasses import dataclass
from typing import List, Set, Tuple, Dict, FrozenSet, Iterator, Any
from collections import defaultdict, deque
import time

# 1. Datalog AST
@dataclass(frozen=True)
class Term:
    name: str
    is_var: bool = True
    @staticmethod
    def Var(name: str): return Term(name, True)
    @staticmethod
    def Const(name: str): return Term(name, False)

Atom = Tuple[str, Tuple[Term,...]] # pred(args...)

@dataclass
class Rule:
    head: Atom
    body: List[Atom]

Program = List[Rule]
Database = Dict[str, Set[Tuple[str,...]]] # pred -> set of tuples

# 2. Substitution + unification
Subst = Dict[str, str] # var -> const

def apply(atom: Atom, s: Subst) -> Atom:
    pred, args = atom
    new_args = tuple(Term.Const(s.get(a.name, a.name)) if a.is_var else a for a in args)
    return pred, new_args

def unify(atom1: Atom, atom2: Atom, s: Subst = None) -> Subst:
    if s is None: s = {}
    if atom1[0]!= atom2[0] or len(atom1[1])!= len(atom2[1]): return None
    s = dict(s)
    for t1, t2 in zip(atom1[1], atom2[1]):
        if not t1.is_var and not t2.is_var:
            if t1.name!= t2.name: return None
        elif t1.is_var and not t2.is_var:
            if t1.name in s and s[t1.name]!= t2.name: return None
            s[t1.name] = t2.name
        elif not t1.is_var and t2.is_var:
            if t2.name in s and s[t2.name]!= t1.name: return None
            s[t2.name] = t1.name
        else: # both vars
            if t1.name in s: t1_name = s[t1.name]
            else: t1_name = t1.name
            if t2.name in s: t2_name = s[t2.name]
            else: t2_name = t2.name
            if t1_name!= t2_name:
                s[t1.name] = t2_name
    return s

def is_ground(atom: Atom) -> bool:
    return all(not t.is_var for t in atom[1])

# 3. Naive evaluation: R = R ∪ f(R) until fixpoint
def naive_eval(program: Program, edb: Database) -> Database:
    idb: Database = defaultdict(set)
    changed = True
    iters = 0
    while changed:
        changed = False
        iters += 1
        for rule in program:
            for subst in eval_body(rule.body, edb, idb):
                head = apply(rule.head, subst)
                if is_ground(head) and head[1] not in idb[head[0]]:
                    idb[head[0]].add(head[1])
                    changed = True
    print(f"Naive: {iters} iterations")
    return idb

def eval_body(body: List[Atom], edb: Database, idb: Database, subst: Subst = None) -> Iterator[Subst]:
    if subst is None: subst = {}
    if not body: yield subst; return
    atom, *rest = body
    db = edb if atom[0] in edb else idb
    for fact in db[atom[0]]:
        fact_atom = (atom[0], tuple(Term.Const(c) for c in fact))
        s2 = unify(atom, fact_atom, subst)
        if s2 is not None:
            yield from eval_body(rest, edb, idb, s2)

# 4. Semi-naive: only use new facts from last iteration
def semi_naive_eval(program: Program, edb: Database) -> Database:
    idb: Database = defaultdict(set)
    delta: Database = defaultdict(set) # new facts per iteration
    iters = 0
    # First: apply rules using only EDB
    for rule in program:
        for subst in eval_body(rule.body, edb, defaultdict(set)):
            head = apply(rule.head, subst)
            if is_ground(head) and head[1] not in idb[head[0]]:
                idb[head[0]].add(head[1])
                delta[head[0]].add(head[1])
    while any(delta.values()):
        iters += 1
        new_delta: Database = defaultdict(set)
        for rule in program:
            # For each body atom, try using delta instead of full idb
            for i, atom in enumerate(rule.body):
                if atom[0] not in delta: continue
                body2 = rule.body[:i] + rule.body[i+1:]
                for fact in delta[atom[0]]:
                    fact_atom = (atom[0], tuple(Term.Const(c) for c in fact))
                    s0 = unify(atom, fact_atom, {})
                    if s0 is None: continue
                    for subst in eval_body(body2, edb, idb, s0):
                        head = apply(rule.head, subst)
                        if is_ground(head) and head[1] not in idb[head[0]]:
                            idb[head[0]].add(head[1])
                            new_delta[head[0]].add(head[1])
        delta = new_delta
    print(f"Semi-naive: {iters} iterations")
    return idb

# 5. Magic Sets: rewrite program to propagate query bindings
def magic_sets(program: Program, query: Atom) -> Tuple[Program, Atom]:
    """Return rewritten program + magic query. Simplified version."""
    # 1. Create magic predicate for each IDB predicate
    magic_preds = {}
    def magic(p): return f"m_{p}"
    for rule in program:
        magic_preds[rule.head[0]] = magic(rule.head[0])

    new_rules: List[Rule] = []
    # 2. Seed: magic(query) :-.
    mq = (magic(query[0]), query[1])
    new_rules.append(Rule(mq, []))

    # 3. For each rule p(X) :- q1(X,Y), q2(Y,Z).
    # Add: m_q1(X,Y) :- m_p(X), q2(Y,Z). etc, passing bindings
    for rule in program:
        p = rule.head
        mp = (magic(p[0]), p[1])
        # Adorn: if head vars bound, propagate to body
        for i, atom in enumerate(rule.body):
            # Create magic rule for this body atom
            m_atom = (magic(atom[0]), atom[1])
            body2 = [mp] + [a for j, a in enumerate(rule.body) if j!= i]
            new_rules.append(Rule(m_atom, body2))
        # Modified rule: p(X) :- m_p(X), body...
        new_rules.append(Rule(rule.head, [mp] + rule.body))

    return new_rules, mq

def run_query(program: Program, edb: Database, query: Atom, optimize=True) -> Set[Tuple[str,...]]:
    if optimize:
        prog2, mq = magic_sets(program, query)
        # Evaluate rewritten program, but only return facts for original query pred
        idb = semi_naive_eval(prog2, edb)
        return {t for t in idb[query[0]] if unify(query, (query[0], tuple(Term.Const(c) for c in t))) is not None}
    else:
        idb = semi_naive_eval(program, edb)
        return idb[query[0]]

# 6. Demo: transitive closure with filter
def demo():
    # EDB: edge(X,Y)
    edb: Database = {
        "edge": {("a","b"), ("b","c"), ("c","d"), ("d","e"), ("x","y"), ("y","z")}
    }
    # path(X,Y) :- edge(X,Y).
    # path(X,Y) :- edge(X,Z), path(Z,Y).
    path_xy = ("path", (Term.Var("X"), Term.Var("Y")))
    path = [
        Rule(path_xy, [("edge", (Term.Var("X"), Term.Var("Y")))]),
        Rule(path_xy, [("edge", (Term.Var("X"), Term.Var("Z"))),
                       ("path", (Term.Var("Z"), Term.Var("Y")))])
    ]

    print("=== Naive vs Semi-naive ===")
    start = time.time()
    naive_eval(path, edb)
    t1 = time.time() - start
    start = time.time()
    semi_naive_eval(path, edb)
    t2 = time.time() - start
    print(f"Time: naive {t1:.4f}s semi {t2:.4f}s")

    print("\n=== Query: path('a', Y) without magic ===")
    start = time.time()
    res = run_query(path, edb, ("path", (Term.Const("a"), Term.Var("Y"))), optimize=False)
    print(f"Derived all paths then filter: {sorted(res)} in {time.time()-start:.4f}s")

    print("\n=== Query: path('a', Y) with magic sets ===")
    start = time.time()
    res2 = run_query(path, edb, ("path", (Term.Const("a"), Term.Var("Y"))), optimize=True)
    print(f"Magic only derives reachable from 'a': {sorted(res2)} in {time.time()-start:.4f}s")

    # Larger demo
    print("\n=== Large graph ===")
    n = 200
    big_edb = {"edge": {(f"n{i}", f"n{i+1}") for i in range(n)}}
    start = time.time()
    run_query(path, big_edb, ("path", (Term.Const("n0"), Term.Var("Y"))), optimize=False)
    t_no = time.time() - start
    start = time.time()
    run_query(path, big_edb, ("path", (Term.Const("n0"), Term.Var("Y"))), optimize=True)
    t_yes = time.time() - start
    print(f"Chain 0->200: no magic {t_no:.3f}s magic {t_yes:.3f}s speedup {t_no/t_yes:.1f}x")

if __name__ == "__main__":
    demo()