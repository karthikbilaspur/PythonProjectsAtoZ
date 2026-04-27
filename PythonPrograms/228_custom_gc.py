#!/usr/bin/env python3
import ctypes
import gc as pygc
from typing import Any, List, Set, Dict, Optional
from dataclasses import dataclass, field
import time
import sys

# Disable Python's GC so it doesn't interfere with our demo
pygc.disable()

@dataclass
class VMObject:
    """Base object in our VM heap. All VM values are VMObjects."""
    type: str
    fields: Dict[str, 'VMObject'] = field(default_factory=dict)

    # GC metadata - hidden from VM code
    _marked: bool = field(default=False, repr=False)
    _size: int = field(default=16, repr=False) # pretend size in bytes
    _id: int = field(default_factory=lambda: id(VMObject), repr=False)

    def __post_init__(self):
        self._id = VMObject._next_id()
        Heap.alloc_count += 1
        Heap.bytes_alloc += self._size

    _id_counter = 0
    @classmethod
    def _next_id(cls):
        cls._id_counter += 1
        return cls._id_counter

    def __hash__(self):
        return self._id

class Heap:
    """The VM heap + GC."""
    objects: List[VMObject] = []
    alloc_count = 0
    free_count = 0
    bytes_alloc = 0
    bytes_free = 0
    gc_runs = 0

    @classmethod
    def new(cls, typ: str, **fields) -> VMObject:
        """Allocate new object on heap."""
        obj = VMObject(type=typ, fields=fields)
        cls.objects.append(obj)
        return obj

    @classmethod
    def mark(cls, obj: Optional[VMObject]):
        """Mark phase: DFS from roots."""
        if obj is None or obj._marked:
            return
        obj._marked = True
        # Recurse into fields
        for child in obj.fields.values():
            cls.mark(child)

    @classmethod
    def sweep(cls):
        """Sweep phase: free unmarked objects."""
        live = []
        for obj in cls.objects:
            if obj._marked:
                obj._marked = False # reset for next GC
                live.append(obj)
            else:
                cls.free_count += 1
                cls.bytes_free += obj._size
                # In real VM: return memory to allocator
                del obj
        cls.objects = live

    @classmethod
    def collect(cls, roots: List[VMObject]):
        """Run full mark-sweep. Roots = stack, globals, etc."""
        start = time.time()
        before = len(cls.objects)
        before_bytes = cls.bytes_alloc - cls.bytes_free

        # 1. Mark: trace from all roots
        for root in roots:
            cls.mark(root)

        # 2. Sweep: free unmarked
        cls.sweep()

        after = len(cls.objects)
        after_bytes = cls.bytes_alloc - cls.bytes_free
        cls.gc_runs += 1
        dt = (time.time() - start) * 1000
        print(f"[GC] {before} -> {after} objs, {before_bytes} -> {after_bytes} bytes, {dt:.2f}ms")

    @classmethod
    def stats(cls):
        live_bytes = cls.bytes_alloc - cls.bytes_free
        return {
            "allocated": cls.alloc_count,
            "freed": cls.free_count,
            "live_objs": len(cls.objects),
            "live_bytes": live_bytes,
            "gc_runs": cls.gc_runs,
        }

class VM:
    """Tiny VM with stack + globals as GC roots."""
    def __init__(self):
        self.stack: List[VMObject] = [] # root
        self.globals: Dict[str, VMObject] = {} # root
        self.heap_threshold = 1024 # bytes, trigger GC

    def push(self, obj: VMObject):
        self.stack.append(obj)
        self.maybe_gc()

    def pop(self) -> VMObject:
        return self.stack.pop()

    def set_global(self, name: str, obj: VMObject):
        self.globals[name] = obj
        self.maybe_gc()

    def get_global(self, name: str) -> VMObject:
        return self.globals[name]

    def maybe_gc(self):
        """Trigger GC if heap grew past threshold."""
        live_bytes = Heap.bytes_alloc - Heap.bytes_free
        if live_bytes > self.heap_threshold:
            self.collect()

    def collect(self):
        """GC roots = everything on stack + all globals."""
        roots = self.stack + list(self.globals.values())
        Heap.collect(roots)

    def new(self, typ: str, **fields) -> VMObject:
        obj = Heap.new(typ, **fields)
        return obj

def demo():
    vm = VM()
    vm.heap_threshold = 512 # GC often for demo

    print("=== Demo: allocate cycles, collect ===")
    # 1. Allocate some objects
    for i in range(10):
        obj = vm.new("int", value=vm.new("raw", val=i))
        vm.push(obj)

    print("Before pop:", Heap.stats())

    # 2. Pop most, making them unreachable
    while len(vm.stack) > 2:
        vm.pop()

    print("After pop, before GC:", Heap.stats())
    vm.collect() # explicit
    print("After GC:", Heap.stats())

    # 3. Create cycle: a -> b -> a. Still collectible if not in roots.
    print("\n=== Demo: cycle collection ===")
    a = vm.new("node", name=vm.new("str", val="A"))
    b = vm.new("node", name=vm.new("str", val="B"))
    a.fields["next"] = b
    b.fields["next"] = a
    vm.set_global("cycle", a)
    print("With cycle in globals:", Heap.stats())

    del vm.globals["cycle"] # drop root
    vm.collect()
    print("After dropping root:", Heap.stats())
    # Mark-sweep handles cycles. Refcounting wouldn't.

    # 4. Stress: allocate lots, keep little
    print("\n=== Demo: allocation stress ===")
    vm.heap_threshold = 100_000
    start = time.time()
    for i in range(50_000):
        lst = vm.new("list")
        lst.fields["0"] = vm.new("int", val=i)
        lst.fields["1"] = vm.new("int", val=i+1)
        if i % 1000 == 0:
            vm.set_global("keep", lst) # keep 1 in 1000
    dt = time.time() - start
    print(f"Allocated 50k lists in {dt:.3f}s")
    print("Final:", Heap.stats())

if __name__ == "__main__":
    demo()
    print("\nPython GC re-enabled")
    pygc.enable()