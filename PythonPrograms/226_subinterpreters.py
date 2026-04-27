#!/usr/bin/env python3
import _interpreters
import _interpchannels as channels
import threading
import time
import os
from typing import List

def cpu_work(n: int) -> int:
    """Pure Python CPU-bound work. In main interpreter, GIL serializes threads."""
    s = 0
    for i in range(n):
        s += i * i
    return s

def subinterpreter_task(code: str, recv_chan_id: int, send_chan_id: int):
    """Runs inside a subinterpreter. Can only communicate via channels."""
    interp = _interpreters.create()
    try:
        # Channels are the only way to pass data. No shared memory.
        _interpreters.run_string(interp, f"""
import _interpchannels as channels
recv = channels.RecvChannel({recv_chan_id})
send = channels.SendChannel({send_chan_id})

{code}

# Signal done
send.send(None)
""")
    finally:
        _interpreters.destroy(interp)

def demo_parallel_cpu():
    print("=== Demo 1: CPU parallelism vs threads ===")
    n = 20_000_000
    workers = 8

    # 1. Threads: serialized by GIL
    start = time.time()
    threads: List[threading.Thread] = []
    for _ in range(workers):
        t = threading.Thread(target=cpu_work, args=(n,))
        t.start()
        threads.append(t)
    for t in threads:
        t.join()
    dt_threads = time.time() - start
    print(f"Threads: {dt_threads:.3f}s for {workers}x{n:,} ops. GIL serializes.")

    # 2. Subinterpreters: parallel, each has its own GIL
    start = time.time()
    interp_threads: List[threading.Thread] = []
    chans = []
    for _ in range(workers):
        recv_chan = channels.create()
        send_chan = channels.create()
        chans.append((recv_chan, send_chan))
        code = f"""
msg = recv.recv()
s = 0
for i in range({n}):
    s += i * i
send.send(s)
"""
        t = threading.Thread(target=subinterpreter_task, args=(code, recv_chan.id, send_chan.id))
        t.start()
        interp_threads.append(t)

    # Send start signal, collect results
    results = []
    for recv_chan, send_chan in chans:
        channels.SendChannel(recv_chan.id).send("go")
        results.append(channels.RecvChannel(send_chan.id).recv()) # partial result
        channels.RecvChannel(send_chan.id).recv() # None done signal

    for t in interp_threads:
        t.join()
    dt_interp = time.time() - start
    print(f"Subinterpreters: {dt_interp:.3f}s speedup: {dt_threads/dt_interp:.1f}x")
    print(f"Results match: {len(set(results)) == 1}")

def demo_isolation():
    print("\n=== Demo 2: Isolation ===")
    interp1 = _interpreters.create()
    interp2 = _interpreters.create()

    # Each has separate sys.modules, globals, no shared state
    _interpreters.run_string(interp1, "import sys; x = 42; sys.my_state = 'interp1'")
    _interpreters.run_string(interp2, "import sys; x = 99; sys.my_state = 'interp2'")

    # Read back via channel
    ch1 = channels.create()
    ch2 = channels.create()
    _interpreters.run_string(interp1, f"import _interpchannels as c; c.SendChannel({ch1.id}).send((x, sys.my_state))")
    _interpreters.run_string(interp2, f"import _interpchannels as c; c.SendChannel({ch2.id}).send((x, sys.my_state))")

    r1 = channels.RecvChannel(ch1.id).recv()
    r2 = channels.RecvChannel(ch2.id).recv()
    print(f"Interp1: {r1}")
    print(f"Interp2: {r2}")
    print("No shared state. Importing numpy in one won’t affect the other.")

    _interpreters.destroy(interp1)
    _interpreters.destroy(interp2)

def demo_worker_pool():
    print("\n=== Demo 3: Worker pool pattern ===")
    class SubinterpPool:
        def __init__(self, size: int):
            self.size = size
            self.interps = [_interpreters.create() for _ in range(size)]
            self.req_ch = [channels.create() for _ in range(size)]
            self.resp_ch = [channels.create() for _ in range(size)]
            # Start worker loop in each interpreter
            for i in range(size):
                _interpreters.run_string(self.interps[i], f"""
import _interpchannels as ch
req = ch.RecvChannel({self.req_ch[i].id})
resp = ch.SendChannel({self.resp_ch[i].id})
while True:
    code = req.recv()
    if code is None: break
    loc = {{}}
    exec(code, {{}}, loc)
    resp.send(loc.get('result'))
""")

        def submit(self, i: int, code: str):
            channels.SendChannel(self.req_ch[i].id).send(code)

        def get(self, i: int):
            return channels.RecvChannel(self.resp_ch[i].id).recv()

        def shutdown(self):
            for i in range(self.size):
                channels.SendChannel(self.req_ch[i].id).send(None)
            for interp in self.interps:
                _interpreters.destroy(interp)

    pool = SubinterpPool(4)
    tasks = [f"result = sum(i*i for i in range({1000000*(i+1)}))" for i in range(8)]

    start = time.time()
    for idx, task in enumerate(tasks):
        pool.submit(idx % 4, task)
    results = [pool.get(i % 4) for i in range(8)]
    dt = time.time() - start
    print(f"8 tasks on 4 subinterpreters: {dt:.3f}s")
    print(f"First result: {results[0]}")
    pool.shutdown()

if __name__ == "__main__":
    print(f"CPython: {'.'.join(map(str, sys.version_info[:3]))}")
    print(f"Has _interpreters: {hasattr(_interpreters, 'create')}")
    print(f"PID: {os.getpid()}")
    demo_parallel_cpu()
    demo_isolation()
    demo_worker_pool()