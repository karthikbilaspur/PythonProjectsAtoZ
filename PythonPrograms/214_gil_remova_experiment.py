#!/usr/bin/env python3
import subprocess
import os
import sys
import shutil
import time
import threading
import multiprocessing
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

ROOT = Path.cwd() / "cpython_builds"
CPYTHON_GIL = ROOT / "cpython-gil"
CPYTHON_NOGIL = ROOT / "cpython-nogil"
REPO = "https://github.com/python/cpython.git"
BRANCH = "main" # 3.13+ has --disable-gil

def run(cmd, cwd=None, env=None):
    print(f"$ {cmd}")
    res = subprocess.run(cmd, shell=True, cwd=cwd, env=env,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if res.returncode!= 0:
        print(res.stdout)
        raise RuntimeError(f"Command failed: {cmd}")
    return res.stdout

def clone_cpython():
    ROOT.mkdir(exist_ok=True)
    if not CPYTHON_GIL.exists():
        run(f"git clone --depth=1 --branch {BRANCH} {REPO} {CPYTHON_GIL}")
    if not CPYTHON_NOGIL.exists():
        shutil.copytree(CPYTHON_GIL, CPYTHON_NOGIL)

def build_cpython(path: Path, disable_gil: bool = False):
    print(f"\n=== Building {'no-GIL' if disable_gil else 'GIL'} CPython at {path} ===")
    env = os.environ.copy()
    env["CFLAGS"] = "-O3" # optimize for fair benchmark

    configure_flags = "--with-ensurepip=install"
    if disable_gil:
        configure_flags += " --disable-gil"

    run("./configure " + configure_flags, cwd=path, env=env)
    cpu_count = multiprocessing.cpu_count()
    run(f"make -j{cpu_count}", cwd=path, env=env)
    run("./python -m ensurepip", cwd=path)

    # Verify build
    out = run("./python -c 'import sys; print(sys._is_gil_enabled())'", cwd=path)
    gil_enabled = out.strip() == "True"
    print(f"GIL enabled: {gil_enabled}")
    assert gil_enabled!= disable_gil, "Build flag mismatch!"

    return path / "python"

def cpu_bound_task(n=10_000_000):
    """Pure Python CPU work. GIL hurts this under threads."""
    total = 0
    for i in range(n):
        total += i * i
    return total

def benchmark_threads(python_bin: Path, threads: int, name: str):
    """Run CPU-bound work across threads. Measures wall time."""
    code = f"""
import time, threading, sys
def work():
    total = 0
    for i in range(5_000_000):
        total += i * i
    return total

ts = []
for _ in range({threads}):
    t = threading.Thread(target=work)
    t.start()
    ts.append(t)
start = time.time()
for t in ts: t.join()
print(time.time() - start)
"""
    start = time.time()
    out = run(f"{python_bin} -c {repr(code)}")
    wall = float(out.strip().splitlines()[-1])
    print(f"{name}: {threads} threads took {wall:.2f}s")
    return wall

def benchmark_pyperformance(python_bin: Path, name: str):
    """Run pyperformance suite for broader comparison"""
    print(f"\n=== Running pyperformance on {name} ===")
    try:
        run(f"{python_bin} -m pip install pyperformance")
        out = run(f"{python_bin} -m pyperformance run -b json_dumps,regex_compile,pickle", timeout=600)
        print(out[-1000:]) # last bit of output
    except Exception as e:
        print(f"pyperformance failed: {e}")

def main():
    if sys.platform == "win32":
        print("This script targets Linux/macOS. GIL builds work on Windows but --disable-gil is POSIX for now.")
        return

    clone_cpython()

    gil_py = build_cpython(CPYTHON_GIL, disable_gil=False)
    nogil_py = build_cpython(CPYTHON_NOGIL, disable_gil=True)

    print("\n=== Thread scaling benchmark ===")
    print("Task: pure Python CPU loop. GIL should bottleneck, no-GIL should scale.")

    results = {}
    for threads in [1, 2, 4, 8]:
        gil_time = benchmark_threads(gil_py, threads, f"GIL")
        nogil_time = benchmark_threads(nogil_py, threads, f"no-GIL")
        results[threads] = {"gil": gil_time, "nogil": nogil_time}

    print("\n=== Summary ===")
    print("Threads | GIL time | no-GIL time | Speedup")
    print("--------|----------|-------------|--------")
    for t in sorted(results):
        g, n = results[t]["gil"], results[t]["nogil"]
        speedup = g / n if n > 0 else 0
        print(f"{t:7} | {g:8.2f}s | {n:11.2f}s | {speedup:6.2f}x")

    print("\n=== pyperformance ===")
    print("Running a subset on both builds. This shows real-world mixed workloads.")
    benchmark_pyperformance(gil_py, "GIL")
    benchmark_pyperformance(nogil_py, "no-GIL")

    print(f"\nBinaries left at:\nGIL: {gil_py}\nno-GIL: {nogil_py}")
    print("Test manually:./python -X gil=0 # force GIL off if built with --disable-gil")
    print("Check:./python -c 'import sys; print(sys._is_gil_enabled())'")

if __name__ == "__main__":
    main()