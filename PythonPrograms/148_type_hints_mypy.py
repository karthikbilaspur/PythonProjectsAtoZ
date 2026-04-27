from __future__ import annotations # Postponed evaluation for forward refs

from typing import (
    Any, Callable, Dict, Generic, Iterable, List, Literal, Optional,
    Protocol, Sequence, Tuple, TypeVar, Union, overload
)
from typing_extensions import TypedDict, NotRequired
from dataclasses import dataclass
from enum import Enum

# ==================== 1. TYPE VARIABLES & GENERICS ====================

T = TypeVar("T")
U = TypeVar("U")
K = TypeVar("K") # Key type
V = TypeVar("V") # Value type

class Stack(Generic[T]):
    """Generic stack that works with any type"""
    def __init__(self) -> None:
        self._items: List[T] = []

    def push(self, item: T) -> None:
        self._items.append(item)

    def pop(self) -> T:
        if not self._items:
            raise IndexError("pop from empty stack")
        return self._items.pop()

    def peek(self) -> Optional[T]:
        return self._items[-1] if self._items else None

    def is_empty(self) -> bool:
        return len(self._items) == 0

# ==================== 2. TYPEDDICT & LITERAL ====================

class Status(Enum):
    PENDING = "pending"
    ACTIVE = "active"
    DELETED = "deleted"

class UserDict(TypedDict):
    """Dict with required keys and known types"""
    id: int
    name: str
    status: Literal["pending", "active", "deleted"] # Literal restricts values
    email: NotRequired[str] # Optional key in TypedDict

# ==================== 3. PROTOCOL - Structural subtyping ====================

class SupportsClose(Protocol):
    """Any object with a close() -> None method matches this"""
    def close(self) -> None:...

def cleanup_resource(resource: SupportsClose) -> None:
    """Accepts files, sockets, DB connections - anything with.close()"""
    resource.close()

# ==================== 4. CALLABLE & FUNCTION TYPES ====================

Handler = Callable[[int, str], bool] # Type alias for function signature

def process_items(
    items: Sequence[int],
    handler: Handler,
    *, # Force keyword-only args after this
    timeout: float = 30.0,
    retry: bool = False
) -> Dict[str, int]:
    """Process items with a handler function"""
    success: int = 0
    failed: int = 0
    for idx, item in enumerate(items):
        if handler(idx, str(item)):
            success += 1
        else:
            failed += 1
    return {"success": success, "failed": failed, "total": len(items)}

# ==================== 5. OVERLOAD - Different signatures per input type ====================

@overload
def get_id(obj: UserDict) -> int:...

@overload
def get_id(obj: str) -> int:...

@overload
def get_id(obj: None) -> None:...

def get_id(obj: Union[UserDict, str, None]) -> Optional[int]:
    """Returns int for UserDict/str, None for None. Overloads tell mypy exact return type."""
    if obj is None:
        return None
    if isinstance(obj, str):
        return int(obj) if obj.isdigit() else -1
    return obj["id"]

# ==================== 6. DATACLASSES WITH TYPES ====================

@dataclass(frozen=True) # frozen = immutable
class Config:
    host: str
    port: int
    debug: bool = False
    allowed_origins: Tuple[str,...] = () # Tuple, not List, because immutable

    def __post_init__(self) -> None:
        if self.port < 1 or self.port > 65535:
            raise ValueError(f"Invalid port: {self.port}")

# ==================== 7. NARROWING & TYPE GUARDS ====================

def parse_int(value: Union[str, int, None]) -> Optional[int]:
    """mypy --strict requires handling None explicitly"""
    if value is None:
        return None # Early return narrows type
    if isinstance(value, int):
        return value
    # mypy now knows value is str here
    return int(value) if value.isdigit() else None

def get_user_email(user: UserDict) -> Optional[str]:
    """NotRequired key requires.get() or 'in' check"""
    return user.get("email") # Returns str | None, not KeyError

# ==================== 8. GENERIC FUNCTION ====================

def first_or_default(items: Iterable[T], default: U) -> Union[T, U]:
    """Return first item or default. Return type is T or U"""
    for item in items:
        return item
    return default

def map_list(items: List[T], func: Callable[[T], U]) -> List[U]:
    """Map with proper type preservation"""
    return [func(item) for item in items]

# ==================== 9. DEMO CODE WITH REVEAL_TYPE ====================

def main() -> None:
    # Stack[Int]
    int_stack: Stack[int] = Stack()
    int_stack.push(1)
    int_stack.push(2)
    val: Optional[int] = int_stack.pop()
    assert val == 2

    # TypedDict
    user: UserDict = {"id": 1, "name": "Alice", "status": "active"}
    user_id: int = get_id(user) # mypy knows this returns int due to overload

    email: Optional[str] = get_user_email(user) # mypy knows this is str | None

    # Protocol
    class FakeFile:
        def close(self) -> None:
            print("closed")

    cleanup_resource(FakeFile()) # Matches SupportsClose

    # Callable
    def my_handler(idx: int, val: str) -> bool:
        return len(val) > 0

    result: Dict[str, int] = process_items([1, 2, 3], my_handler, timeout=10.0)
    print(result)

    # Generic func
    first: Union[str, int] = first_or_default([], 0) # mypy infers str | int
    mapped: List[int] = map_list(["a", "bb"], len) # List[str] -> List[int]

    # Dataclass
    cfg: Config = Config(host="localhost", port=8000)
    print(cfg)

    # This would fail mypy --strict:
    # def bad(x) -> None:... # Error: untyped function
    # x: Optional[int] = 1; y: int = x # Error: need None check

if __name__ == "__main__":
    main()