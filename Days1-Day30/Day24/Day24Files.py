#!/usr/bin/env python3
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent

FILES = [
    ("01_unittest_basic.py", []),
    ("02_pytest_funcs.py", ["-v"]), # needs pytest: pip install pytest
    ("03_fixtures.py", ["-v"]),
    ("04_timeit_basic.py", []),
    ("05_cprofile.py", []),
    ("06_tracemalloc.py", ["100000"]),
    ("07_doctest.py", ["-v"]),
    ("08_mock.py", []),
    ("09_bench_compare.py", ["50000"]),
    ("10_profile_decorator.py", []),
]

def run_file(fname, args):
    path = HERE / fname
    if not path.exists():
        print(f"Skip {fname}: not found")
        return

    print(f"\n{'='*60}")
    print(f"Running {fname} {' '.join(args)}")
    print('='*60)

    # Use pytest for test files, python for others
    if fname.startswith("02_") or fname.startswith("03_"):
        cmd = [sys.executable, "-m", "pytest", str(path)] + args
    elif fname.startswith("07_"):
        cmd = [sys.executable, "-m", "doctest", "-v", str(path)]
    else:
        cmd = [sys.executable, str(path)] + args

    proc = subprocess.run(cmd)
    if proc.returncode!= 0:
        print(f"{fname} exited with {proc.returncode}")

def main():
    print("Day 24: Testing & Profiling - Running all examples")
    print(f"Python: {sys.executable}")
    print("Note: Install pytest for full run: pip install pytest")

    for fname, args in FILES:
        run_file(fname, args)

    print(f"\n{'='*60}")
    print("All Day 24 files executed")
    print('='*60)

if __name__ == "__main__":
    main()