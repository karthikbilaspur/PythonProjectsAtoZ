"""
199_mutation_testing.py - Mutation Testing with Mutmut

Mutmut: introduces small code mutations (mutants) and runs tests.
If tests still pass, mutant "survived" = weak test.
Goal: kill all mutants = high quality suite.
Run: pip install mutmut pytest
     python 199_mutation_testing.py  # runs full mutmut pipeline
     mutmut run --paths-to-mutate=calc.py  # manual run
     mutmut show 3  # show mutant #3
     mutmut results  # summary
"""
import subprocess
import sys
import os
import textwrap
from pathlib import Path

# --- 1. System under test: simple calculator ---
CALC_CODE = textwrap.dedent("""
    def add(a, b):
        return a + b

    def sub(a, b):
        return a - b

    def mul(a, b):
        return a * b

    def div(a, b):
        if b == 0:
            return 0  # mutant: change to 'return 1' or remove 'if'
        return a / b

    def is_even(n):
        return n % 2 == 0  # mutant: change == to != or 2 to 3

    def clamp(x, lo, hi):
        if x < lo: return lo  # mutant: < to <=
        if x > hi: return hi  # mutant: > to >=
        return x
""")

# --- 2. Test suite: intentionally weak to demo mutation testing ---
TEST_CODE = textwrap.dedent("""
    from calc import add, sub, mul, div, is_even, clamp

    def test_add():
        assert add(1, 2) == 3  # misses add(0,0), add(-1,1)

    def test_sub():
        assert sub(5, 3) == 2  # misses negative cases

    def test_mul():
        assert mul(2, 3) == 6  # misses mul(x,0)

    def test_div():
        assert div(6, 2) == 3.0  # misses div by zero branch
        # missing: assert div(1, 0) == 0

    def test_is_even():
        assert is_even(2) == True  # misses odd case, misses % 3 mutant

    def test_clamp():
        assert clamp(5, 0, 10) == 5  # misses boundary: x==lo, x==hi
""")

# --- 3. Mutmut config: pyproject.toml ---
MUTMUT_CONFIG = textwrap.dedent("""
    [tool.mutmut]
    paths_to_mutate = ["calc.py"]
    tests_dir = "."
    runner = "python -m pytest -x -q"
""")

def write_files(base: Path):
    """Create calc.py, test_calc.py, pyproject.toml"""
    (base / "calc.py").write_text(CALC_CODE)
    (base / "test_calc.py").write_text(TEST_CODE)
    (base / "pyproject.toml").write_text(MUTMUT_CONFIG)
    print(f"Wrote files to {base}")

def run_cmd(cmd: list, cwd: Path):
    """Run subprocess, stream output."""
    print(f"\n$ {' '.join(cmd)}")
    p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True)
    for line in p.stdout:
        print(line, end='')
    return p.wait()

def mutation_report(base: Path):
    """Run mutmut and parse results."""
    # 1. Clean old cache
    run_cmd(["mutmut", "results", "--reset"], base)

    # 2. Run mutation testing
    rc = run_cmd(["mutmut", "run"], base)
    if rc not in (0, 1): # 1 = some mutants survived, ok
        print("Mutmut run failed")
        return

    # 3. Show summary
    run_cmd(["mutmut", "results"], base)

    # 4. Show surviving mutants as actionable items
    print("\n=== Surviving mutants: add tests to kill these ===")
    run_cmd(["mutmut", "show", "surviving"], base)

    # 5. Compute mutation score
    out = subprocess.check_output(["mutmut", "results"], cwd=base, text=True)
    killed = survived = 0
    for line in out.splitlines():
        if "Killed" in line: killed = int(line.split()[-1])
        if "Survived" in line: survived = int(line.split()[-1])
    total = killed + survived
    score = 100 * killed / total if total else 0
    print(f"\nMutation score: {killed}/{total} = {score:.1f}%")
    if survived:
        print("Add tests for surviving mutants to reach 100%.")
    else:
        print("All mutants killed. Strong test suite!")

def main():
    base = Path("./mutmut_demo")
    base.mkdir(exist_ok=True)
    write_files(base)

    if "--init-only" in sys.argv:
        print("Init done. Run: cd mutmut_demo && mutmut run")
        return

    mutation_report(base)

if __name__ == "__main__":
    main()