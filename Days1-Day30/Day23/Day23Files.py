#!/usr/bin/env python3
import subprocess
import sys
import os
from pathlib import Path

HERE = Path(__file__).parent

FILES = [
    ("01_pool_map.py", ["8"]),
    ("02_process.py", ["worker1", "worker2", "worker3"]),
    ("03_queue_ipc.py", ["5"]),
    ("04_lock.py", ["6"]),
    ("05_executor.py", []),  # reads stdin, so we pipe some data
    ("06_as_completed.py", ["6"]),
    ("07_shared_value.py", ["8"]),
    ("08_init_worker.py", ["4"]),
    ("09_cpu_vs_async.py", ["20000000"]),  # smaller than default so it runs faster
    ("10_chunksize.py", ["100", "--chunk", "5"]),
]

def run_file(fname, args):
    path = HERE / fname
    if not path.exists():
        print(f"Skip {fname}: not found")
        return
    
    print(f"\n{'='*60}")
    print(f"Running {fname} {' '.join(args)}")
    print('='*60)
    
    cmd = [sys.executable, str(path)] + args
    
    if fname == "05_executor.py":
        # pipe test data since it reads stdin
        proc = subprocess.run(cmd, input="1000\n2000\n3000\n", text=True)
    else:
        proc = subprocess.run(cmd)
    
    if proc.returncode != 0:
        print(f"{fname} exited with {proc.returncode}")

def main():
    print("Day 23: Multiprocessing & Parallel CPU - Running all examples")
    print(f"Python: {sys.executable}")
    print(f"CPUs: {os.cpu_count()}")
    
    for fname, args in FILES:
        run_file(fname, args)
    
    print(f"\n{'='*60}")
    print("All Day 23 files executed")
    print('='*60)

if __name__ == "__main__":
    main()