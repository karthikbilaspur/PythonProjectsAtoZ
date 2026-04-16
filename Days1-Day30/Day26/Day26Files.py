#!/usr/bin/env python3
"""
Day 26: Type Hints & Static Analysis

Focus: Make large codebases safe. Catch bugs before runtime with mypy/pyright.
Covers the 80% of typing you'll use: basics, generics, Protocol, TypedDict, overload, Literal, Final.

Run normally: python Day26.py
Run with mypy: mypy --strict Day26.py
Requires: Python 3.10+ for some syntax. pip install mypy to type-check.

Concepts:
1. Basic hints + reveal_type for debugging
2. Generic[T], TypeVar, containers
3. Protocol for structural subtyping
4. TypedDict for JSON/dict shapes
5. @overload for different arg signatures
6. Literal + Final for constants/enums
7. Dataclass with full types
8. Runtime type checking with isinstance + get_type_hints
9. NewType for domain types
10. Annotated + metadata
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import (
    Any, Callable, Final, Generic, Iterable, Literal, NewType, Protocol,
    TypedDict, TypeVar, Union, overload, get_type_hints, get_args, get_origin,
    Annotated
)

# 1. BASIC HINTS + reveal_type
def add(a: int, b: int) -> int:
    return a + b

def greet(name: str, times: int = 1) -> list[str]:
    return [f"Hi {name}"] * times

# reveal_type(add(1, 2)) # Uncomment when running mypy to see: Revealed type is "builtins.int"

# 2. GENERICS + TypeVar
T = TypeVar("T")
K = TypeVar("K")
V = TypeVar("V")

class Stack(Generic[T]):
    def __init__(self) -> None:
        self._items: list[T] = []

    def push(self, item: T) -> None:
        self._items.append(item)

    def pop(self) -> T:
        return self._items.pop()

    def empty(self) -> bool:
        return not self._items

def first(items: Iterable[T]) -> T | None:
    for x in items:
        return x
    return None

# 3. PROTOCOL = structural subtyping. No inheritance needed.
class SupportsClose(Protocol):
    def close(self) -> None:...

class SupportsRead(Protocol):
    def read(self, n: int = -1) -> bytes:...

def close_all(resources: Iterable[SupportsClose]) -> None:
    for r in resources:
        r.close()

class FakeFile:
    def read(self, n: int = -1) -> bytes:
        return b"data"
    def close(self) -> None:
        pass

# 4. TYPEDDICT for dicts with known keys. Great for JSON APIs.
class User(TypedDict):
    id: int
    name: str
    active: bool

class UserOptional(TypedDict, total=False):
    email: str
    age: int

class FullUser(User, UserOptional): # merge
    pass

def get_user_name(u: User) -> str:
    return u["name"] # mypy knows "name" exists

# 5. OVERLOAD: different return types based on args
@overload
def process(data: str) -> str:...
@overload
def process(data: bytes) -> bytes:...
@overload
def process(data: None) -> None:...

def process(data: str | bytes | None) -> str | bytes | None:
    if data is None:
        return None
    if isinstance(data, bytes):
        return data.upper()
    return data.upper()

# 6. LITERAL + FINAL
Mode = Literal["read", "write", "append"]
DEFAULT_TIMEOUT: Final = 30

def open_file(path: str, mode: Mode, timeout: int = DEFAULT_TIMEOUT) -> None:
    print(f"Opening {path} mode={mode} timeout={timeout}")

# DEFAULT_TIMEOUT = 60 # mypy error: Cannot assign to final name

# 7. DATACLASS with full types
@dataclass(frozen=True, slots=True)
class Point:
    x: float
    y: float
    label: str = ""
    meta: dict[str, Any] = field(default_factory=dict)

    def distance(self, other: Point) -> float:
        return ((self.x - other.x) ** 2 + (self.y - other.y) ** 2) ** 0.5

# 8. NEWTYPE for domain safety. UserId and int are not interchangeable to mypy.
UserId = NewType("UserId", int)
PostId = NewType("PostId", int)

def fetch_user(uid: UserId) -> User:
    return {"id": uid, "name": "Ash", "active": True}

# 9. ANNOTATED for extra metadata. Tools like pydantic/fastapi use this.
MaxLen = Annotated[str, "max_length=50"]

def set_username(name: MaxLen) -> None:
    print(f"username={name}")

# 10. RUNTIME TYPE CHECK using introspection
def check_dict_matches_typeddict(data: dict[str, Any], td: type) -> bool:
    hints = get_type_hints(td, include_extras=False)
    for key, typ in hints.items():
        if key not in data:
            # check if key is required. TypedDict.__required_keys__ exists at runtime
            if key in getattr(td, "__required_keys__", set()):
                return False
            continue
        if not isinstance(data[key], get_origin(typ) or typ):
            # shallow check only. Full check needs recursion.
            if get_origin(typ) is Literal:
                if data[key] not in get_args(typ):
                    return False
            else:
                return False
    return True

def demo() -> None:
    print("=== Day 26 Type Hints Demo ===")

    # 1. basics
    print(add(2, 3), greet("Ash", 2))

    # 2. generics
    s: Stack[int] = Stack()
    s.push(10)
    s.push(20)
    print("stack pop:", s.pop())
    print("first:", first(["a", "b"]))

    # 3. protocol
    f = FakeFile()
    close_all([f])

    # 4. TypedDict
    u: FullUser = {"id": 1, "name": "Ash", "active": True, "email": "a@b.c"}
    print("user:", get_user_name(u))
    print("TypedDict runtime check:", check_dict_matches_typeddict(u, FullUser))

    # 5. overload
    print(process("hi"), process(b"hi"), process(None))

    # 6. Literal
    open_file("a.txt", "read") # open_file("a.txt", "rd") would fail mypy

    # 7. dataclass
    p1 = Point(0, 0)
    p2 = Point(3, 4, "B")
    print("distance:", p1.distance(p2))

    # 8. NewType
    uid = UserId(123)
    # fetch_user(123) # mypy error: int vs UserId
    print("fetch_user:", fetch_user(uid))

    # 9. Annotated
    set_username("ash_ketchum")

    print("\nRun mypy --strict Day26.py to see static analysis.")
    print("Try breaking types and re-run mypy to see errors.")

if __name__ == "__main__":
    demo()