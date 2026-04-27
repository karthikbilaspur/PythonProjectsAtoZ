#!/usr/bin/env python3
import angr
import claripy
import logging
import os
import tempfile
import subprocess
from typing import List, Set, Tuple

# Quiet angr logs
logging.getLogger('angr').setLevel(logging.ERROR)
logging.getLogger('cle').setLevel(logging.ERROR)

def compile_c(code: str, name: str = "target") -> str:
    """Helper: compile C to binary for analysis."""
    fd, path = tempfile.mkstemp(suffix=f"_{name}", text=False)
    os.close(fd)
    c_path = path + ".c"
    with open(c_path, 'w') as f:
        f.write(code)
    bin_path = path + ".bin"
    subprocess.run(["gcc", "-g", "-o", bin_path, c_path], check=True)
    os.unlink(c_path)
    return bin_path

class ConcolicExecutor:
    def __init__(self, binary: str):
        self.binary = binary
        self.proj = angr.Project(binary, auto_load_libs=False)
        self.cfg = None # build lazily

    def explore(self, max_iterations=100, max_time=60) -> List[bytes]:
        """Concolic loop: start with random input, flip branches to cover new paths."""
        inputs: List[bytes] = []
        covered_addrs: Set[int] = set()
        worklist: List[Tuple[bytes, List[int]]] = [] # (input, path_addrs)

        # Seed: random or zero
        seed = b"A" * 16
        worklist.append((seed, []))

        iters = 0
        start = time.time()
        while worklist and iters < max_iterations and time.time() - start < max_time:
            iters += 1
            inp, _ = worklist.pop(0)
            print(f"[{iters}] Testing input: {inp!r}")
            new_inputs = self._run_concrete_symbolic(inp, covered_addrs)
            inputs.append(inp)
            for new_inp, new_path in new_inputs:
                if new_inp not in [i for i,_ in worklist] and new_inp not in inputs:
                    worklist.append((new_inp, new_path))
        print(f"Done. Found {len(inputs)} inputs, covered {len(covered_addrs)} blocks")
        return inputs

    def _run_concrete_symbolic(self, concrete: bytes, covered: Set[int]) -> List[Tuple[bytes, List[int]]]:
        """Run with concrete input, collect constraints, generate new inputs."""
        # 1. Make symbolic stdin with concrete value
        stdin_size = len(concrete)
        sym_stdin = claripy.BVS('stdin', stdin_size * 8)
        state = self.proj.factory.entry_state(stdin=sym_stdin)
        # Constrain symbolic stdin to concrete value for this run
        concrete_bvv = claripy.BVV(concrete)
        state.solver.add(sym_stdin == concrete_bvv)

        simgr = self.proj.factory.simulation_manager(state)
        simgr.use_technique(angr.exploration_techniques.Tracer(trace=[]))
        simgr.use_technique(angr.exploration_techniques.LoopSeer(bound=50))

        path_addrs = []
        new_inputs = []

        # 2. Step and collect branch constraints
        while simgr.active and len(simgr.active) == 1:
            st = simgr.active[0]
            path_addrs.append(st.addr)
            covered.add(st.addr)
            simgr.step()
            # If we hit a branch, try to flip it
            if len(simgr.active) > 1:
                for alt in simgr.active[1:]:
                    # Build constraints for alt path
                    cons = alt.solver.constraints
                    if alt.solver.satisfiable():
                        new_inp = alt.solver.eval(sym_stdin, cast_to=bytes)
                        if new_inp!= concrete:
                            new_inputs.append((new_inp, []))
                # Keep exploring first successor
                simgr.active = [simgr.active[0]]
            elif len(simgr.active) == 0:
                break

        # 3. Also try systematic branch flipping using path predicate
        # Get final state, negate last constraint
        if simgr.deadended:
            st = simgr.deadended[0]
            for i, c in enumerate(st.solver.constraints):
                # Try negating each constraint
                s = st.solver.branch()
                s.add(claripy.Not(c))
                if s.satisfiable():
                    new_inp = s.eval(sym_stdin, cast_to=bytes)
                    if new_inp!= concrete:
                        new_inputs.append((new_inp, []))
        return new_inputs

    def find_crash(self, max_iterations=200) -> Optional[bytes]:
        """Concolic search for input that reaches 'crash' symbol or causes signal."""
        # Hook: find address of 'crash' func or SIGSEGV
        crash_addrs = []
        if 'crash' in self.proj.loader.main_object.symbols_by_name:
            crash_addrs.append(self.proj.loader.main_object.symbols_by_name['crash'].rebased_addr)

        inputs = self.explore(max_iterations=max_iterations)
        for inp in inputs:
            state = self.proj.factory.entry_state(stdin=inp)
            simgr = self.proj.factory.simulation_manager(state)
            simgr.explore(find=crash_addrs, avoid=)
            if simgr.found:
                print(f"Crash input: {inp!r}")
                return inp
        return None

# Demo C program with branches + bug
DEMO_C = r"""
#include <stdio.h>
#include <unistd.h>
#include <string.h>

void crash() { *(volatile int*)0 = 0; } // SIGSEGV

int check(char* s) {
    int x = 0;
    if (s[0] == 'B') x++;
    if (s[1] == 'A') x++;
    if (s[2] == 'D') x++;
    if (s[3] == '!') x++;
    if (x == 4) crash(); // bug if "BAD!"
    if (s[4] == 'Z') return 1;
    return 0;
}

int main() {
    char buf[16] = {0};
    read(0, buf, 15);
    check(buf);
    return 0;
}
"""

def demo():
    print("=== Compiling target ===")
    bin_path = compile_c(DEMO_C, "check")
    print(f"Binary: {bin_path}")

    print("\n=== Concolic exploration ===")
    eng = ConcolicExecutor(bin_path)
    inputs = eng.explore(max_iterations=50)
    print("Inputs found:")
    for i, inp in enumerate(inputs): print(f"{i}: {inp!r}")

    print("\n=== Finding crash ===")
    crash_inp = eng.find_crash()
    if crash_inp:
        print(f"Crash input: {crash_inp!r}")
        # Verify
        p = subprocess.run([bin_path], input=crash_inp, capture_output=True)
        print(f"Exit code: {p.returncode}, stderr: {p.stderr}")
    else:
        print("No crash found")
    os.unlink(bin_path)

if __name__ == "__main__":
    import time
    demo()