#!/usr/bin/env python3
from dataclasses import dataclass
from typing import Dict, List, Set, Union, Optional
import sys

# 1. AST for our toy language
@dataclass(frozen=True)
class EVar: name: str
@dataclass(frozen=True)
class EInt: value: int
@dataclass(frozen=True)
class EBool: value: bool
@dataclass(frozen=True)
class ELam: param: str; body: 'Expr' # \x. body
@dataclass(frozen=True)
class EApp: func: 'Expr'; arg: 'Expr' # f x
@dataclass(frozen=True)
class ELet: name: str; val: 'Expr'; body: 'Expr' # let x = val in body
@dataclass(frozen=True)
class EIf: cond: 'Expr'; then: 'Expr'; else_: 'Expr'

Expr = Union[EVar, EInt, EBool, ELam, EApp, ELet, EIf]

# 2. Types + type schemes
@dataclass(frozen=True)
class TVar: name: str # type variable: 'a, 'b
@dataclass(frozen=True)
class TInt: pass
@dataclass(frozen=True)
class TBool: pass
@dataclass(frozen=True)
class TFun: arg: 'Type'; ret: 'Type' # a -> b

Type = Union[TVar, TInt, TBool, TFun]

@dataclass(frozen=True)
class Scheme:
    vars: List[str] # forall vars. type
    type: Type

# 3. Substitution: TVar -> Type
Subst = Dict[str, Type]

def empty_subst() -> Subst: return {}

def apply_subst_ty(s: Subst, t: Type) -> Type:
    if isinstance(t, TVar):
        return s.get(t.name, t)
    if isinstance(t, TFun):
        return TFun(apply_subst_ty(s, t.arg), apply_subst_ty(s, t.ret))
    return t

def apply_subst_scheme(s: Subst, sc: Scheme) -> Scheme:
    # don't substitute bound vars
    s2 = {k: v for k, v in s.items() if k not in sc.vars}
    return Scheme(sc.vars, apply_subst_ty(s2, sc.type))

def apply_subst_env(s: Subst, env: Dict[str, Scheme]) -> Dict[str, Scheme]:
    return {k: apply_subst_scheme(s, v) for k, v in env.items()}

def compose(s1: Subst, s2: Subst) -> Subst:
    # s1 after s2
    return {**s2, **{k: apply_subst_ty(s2, v) for k, v in s1.items()}}

# 4. Unification
class TypeError(Exception): pass

def occurs_check(var: str, t: Type) -> bool:
    if isinstance(t, TVar): return var == t.name
    if isinstance(t, TFun): return occurs_check(var, t.arg) or occurs_check(var, t.ret)
    return False

def unify(t1: Type, t2: Type) -> Subst:
    if t1 == t2: return empty_subst()
    if isinstance(t1, TVar):
        if occurs_check(t1.name, t2): raise TypeError(f"Occurs check: {t1.name} in {t2}")
        return {t1.name: t2}
    if isinstance(t2, TVar):
        return unify(t2, t1)
    if isinstance(t1, TFun) and isinstance(t2, TFun):
        s1 = unify(t1.arg, t2.arg)
        s2 = unify(apply_subst_ty(s1, t1.ret), apply_subst_ty(s1, t2.ret))
        return compose(s2, s1)
    raise TypeError(f"Cannot unify {t1} with {t2}")

# 5. Type environment and generalization
TypeEnv = Dict[str, Scheme]

def free_type_vars_ty(t: Type) -> Set[str]:
    if isinstance(t, TVar): return {t.name}
    if isinstance(t, TFun): return free_type_vars_ty(t.arg) | free_type_vars_ty(t.ret)
    return set()

def free_type_vars_scheme(sc: Scheme) -> Set[str]:
    return free_type_vars_ty(sc.type) - set(sc.vars)

def free_type_vars_env(env: TypeEnv) -> Set[str]:
    res = set()
    for sc in env.values(): res |= free_type_vars_scheme(sc)
    return res

def generalize(env: TypeEnv, t: Type) -> Scheme:
    vars = list(free_type_vars_ty(t) - free_type_vars_env(env))
    return Scheme(vars, t)

def instantiate(sc: Scheme, fresh) -> Type:
    s = {v: TVar(fresh()) for v in sc.vars}
    return apply_subst_ty(s, sc.type)

# 6. Algorithm W
class Infer:
    def __init__(self):
        self.counter = 0

    def fresh(self) -> str:
        self.counter += 1
        return f"t{self.counter}"

    def infer(self, env: TypeEnv, expr: Expr) -> tuple[Subst, Type]:
        if isinstance(expr, EInt):
            return empty_subst(), TInt()
        if isinstance(expr, EBool):
            return empty_subst(), TBool()
        if isinstance(expr, EVar):
            if expr.name not in env: raise TypeError(f"Unbound variable {expr.name}")
            return empty_subst(), instantiate(env[expr.name], self.fresh)
        if isinstance(expr, ELam):
            tv = TVar(self.fresh())
            env2 = {**env, expr.param: Scheme([], tv)}
            s1, t1 = self.infer(env2, expr.body)
            return s1, TFun(apply_subst_ty(s1, tv), t1)
        if isinstance(expr, EApp):
            s1, t1 = self.infer(env, expr.func)
            env1 = apply_subst_env(s1, env)
            s2, t2 = self.infer(env1, expr.arg)
            tv = TVar(self.fresh())
            s3 = unify(apply_subst_ty(s2, t1), TFun(t2, tv))
            return compose(s3, compose(s2, s1)), apply_subst_ty(s3, tv)
        if isinstance(expr, ELet):
            s1, t1 = self.infer(env, expr.val)
            env1 = apply_subst_env(s1, env)
            t1_gen = generalize(env1, t1)
            env2 = {**env1, expr.name: t1_gen}
            s2, t2 = self.infer(env2, expr.body)
            return compose(s2, s1), t2
        if isinstance(expr, EIf):
            s1, t1 = self.infer(env, expr.cond)
            s2 = unify(t1, TBool())
            s12 = compose(s2, s1)
            env12 = apply_subst_env(s12, env)
            s3, t3 = self.infer(env12, expr.then)
            s123 = compose(s3, s12)
            env123 = apply_subst_env(s123, env)
            s4, t4 = self.infer(env123, expr.else_)
            s5 = unify(apply_subst_ty(s4, t3), t4)
            return compose(s5, compose(s4, s123)), apply_subst_ty(s5, t4)
        raise TypeError(f"Unknown expr {expr}")

# 7. Pretty printing
def pp_type(t: Type) -> str:
    if isinstance(t, TInt): return "int"
    if isinstance(t, TBool): return "bool"
    if isinstance(t, TVar): return t.name
    if isinstance(t, TFun):
        l = pp_type(t.arg)
        if isinstance(t.arg, TFun): l = f"({l})"
        return f"{l} -> {pp_type(t.ret)}"

def pp_scheme(sc: Scheme) -> str:
    if not sc.vars: return pp_type(sc.type)
    return f"forall {','.join(sc.vars)}. {pp_type(sc.type)}"

# 8. Top-level with builtins
def run(expr: Expr):
    inf = Infer()
    env: TypeEnv = {
        "add": Scheme([], TFun(TInt(), TFun(TInt(), TInt()))),
        "sub": Scheme([], TFun(TInt(), TFun(TInt(), TInt()))),
        "eq": Scheme(["a"], TFun(TVar("a"), TFun(TVar("a"), TBool()))),
    }
    try:
        s, t = inf.infer(env, expr)
        sc = generalize(empty_subst(), t)
        print(f"Type: {pp_scheme(sc)}")
    except TypeError as e:
        print(f"Type error: {e}")

# 9. Parser-less examples
def demo():
    print("=== Hindley-Milner Demo ===")
    # \x. x : forall a. a -> a
    id_fn = ELam("x", EVar("x"))
    print("id = \\x.x")
    run(id_fn)

    # let id = \x.x in id : forall a. a -> a
    id_id = ELet("id", id_fn, EApp(EVar("id"), EVar("id")))
    print("\nlet id = \\x.x in id id")
    run(id_id)

    # \f. \x. f (f x) : forall a. (a -> a) -> a -> a
    twice = ELam("f", ELam("x", EApp(EVar("f"), EApp(EVar("f"), EVar("x")))))
    print("\ntwice = \\f.\\x.f (f x)")
    run(twice)

    # add 1 : int -> int
    add1 = EApp(EApp(EVar("add"), EInt(1)), EVar("x"))
    add1_fn = ELam("x", add1)
    print("\n\\x. add 1 x")
    run(add1_fn)

    # if eq 1 2 then 3 else 4 : int
    ifexpr = EIf(EApp(EApp(EVar("eq"), EInt(1)), EInt(2)), EInt(3), EInt(4))
    print("\nif eq 1 2 then 3 else 4")
    run(ifexpr)

    # Type error: add 1 true
    bad = EApp(EVar("add"), EInt(1)), EBool(True))
    print("\nadd 1 true")
    run(bad)

if __name__ == "__main__":
    demo()