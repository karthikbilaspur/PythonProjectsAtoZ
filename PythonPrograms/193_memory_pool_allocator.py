"""
193_memory_pool_allocator.py - Custom Memory Pool to Reduce malloc Overhead

Fixed-size pool: preallocates one big buffer, splits into chunks.
alloc() pops from free list O(1). free() pushes back O(1).
No fragmentation, no syscalls after init. Thread-unsafe for brevity.
Run: python 193_memory_pool_allocator.py
"""
import time
import ctypes
import sys
from typing import Optional

class MemoryPool:
    """
    Fixed-size memory pool. Each slot = `chunk_size` bytes.
    Uses a bytearray as backing store + free list of offsets.
    """
    def __init__(self, chunk_size: int, num_chunks: int):
        if chunk_size < 8:
            raise ValueError("chunk_size must be >= 8 for freelist pointer")
        self.chunk_size = chunk_size
        self.num_chunks = num_chunks
        self.total_size = chunk_size * num_chunks

        # Backing buffer: one big allocation
        self.buffer = bytearray(self.total_size)
        self.buf_ptr = ctypes.addressof(ctypes.c_char.from_buffer(self.buffer))

        # Free list: stack of available offsets
        self.free_list: list[int] = list(range(0, self.total_size, chunk_size))
        self.alloc_count = 0
        self.high_water = 0 # max used at once

    def alloc(self) -> Optional[int]:
        """
        Return address of free chunk, or None if exhausted.
        O(1): pop from free list. No syscall.
        """
        if not self.free_list:
            return None # pool exhausted
        offset = self.free_list.pop()
        self.alloc_count += 1
        used = self.num_chunks - len(self.free_list)
        self.high_water = max(self.high_water, used)
        return self.buf_ptr + offset

    def free(self, ptr: int) -> None:
        """
        Return chunk to pool. O(1): push to free list.
        No coalescing needed since fixed size.
        """
        offset = ptr - self.buf_ptr
        if offset < 0 or offset >= self.total_size or offset % self.chunk_size!= 0:
            raise ValueError(f"Invalid ptr {ptr:#x} not from this pool")
        self.free_list.append(offset)
        self.alloc_count -= 1

    def stats(self) -> dict:
        used = self.num_chunks - len(self.free_list)
        return {
            "chunk_size": self.chunk_size,
            "total_chunks": self.num_chunks,
            "used": used,
            "free": len(self.free_list),
            "high_water": self.high_water,
            "total_bytes": self.total_size,
            "utilization": f"{used / self.num_chunks:.1%}",
        }

    def reset(self):
        """Fast reset: rebuild free list, O(n). Useful for arena pattern."""
        self.free_list = list(range(0, self.total_size, self.chunk_size))
        self.alloc_count = 0

# --- Benchmark vs raw malloc via ctypes ---
def benchmark():
    CHUNK = 64 # 64-byte objects
    N = 1_000_000 # 1M allocs

    print(f"Benchmark: {N:,} alloc/free of {CHUNK}-byte chunks")
    print("-" * 55)

    # 1. Raw malloc/free via ctypes
    libc = ctypes.CDLL("libc.so.6" if sys.platform.startswith("linux") else "libc.dylib")
    libc.malloc.argtypes = [ctypes.c_size_t]
    libc.malloc.restype = ctypes.c_void_p
    libc.free.argtypes = [ctypes.c_void_p]

    t0 = time.time()
    ptrs = []
    for _ in range(N):
        p = libc.malloc(CHUNK)
        if not p: raise MemoryError
        ptrs.append(p)
    for p in ptrs:
        libc.free(p)
    t_malloc = time.time() - t0
    print(f"1. malloc/free: {t_malloc:.4f}s")

    # 2. Memory pool
    pool = MemoryPool(CHUNK, N)
    t0 = time.time()
    ptrs = []
    for _ in range(N):
        p = pool.alloc()
        if p is None: raise MemoryError("pool exhausted")
        ptrs.append(p)
    for p in ptrs:
        pool.free(p)
    t_pool = time.time() - t0
    print(f"2. Pool alloc/free: {t_pool:.4f}s speedup={t_malloc/t_pool:.1f}x")
    print("Pool stats:", pool.stats())

    # 3. Pool reset: reuse without free loop
    t0 = time.time()
    for _ in range(N):
        _ = pool.alloc()
    pool.reset() # O(n) but faster than N frees
    t_reset = time.time() - t0
    print(f"3. Pool alloc+reset: {t_reset:.4f}s speedup={t_malloc/t_reset:.1f}x")

    # 4. Show fragmentation benefit
    print("\nFragmentation: pool has 0 external fragmentation.")
    print("malloc may fragment heap after mixed-size alloc/free cycles.")

if __name__ == "__main__":
    benchmark()