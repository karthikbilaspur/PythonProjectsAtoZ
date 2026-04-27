#!/usr/bin/env python3
import subprocess
import sys
from pathlib import Path
import tempfile
import re
import os
from typing import Dict, Any, List

# Example: 2-Phase Commit protocol in Promela
PROMELA_2PC = r'''
#define N 3 /* number of participants */

mtype = { PREPARE, VOTE_YES, VOTE_NO, COMMIT, ABORT, ACK };

chan coord_to_part[N] = [0] of {mtype};
chan part_to_coord = [0] of {mtype, byte}; /* msg, participant id */

byte votes = 0;
byte acks = 0;
bool decided = false;
bool aborted = false;

proctype Coordinator() {
    byte i;
    /* Phase 1: send PREPARE */
    for (i : 0.. N-1) {
        coord_to_part[i]!PREPARE;
    }

    /* Collect votes */
    do
    :: part_to_coord?VOTE_YES(i) -> votes++
    :: part_to_coord?VOTE_NO(i) -> goto abort
    :: votes == N -> break
    od;

    /* Phase 2: COMMIT */
commit:
    decided = true;
    for (i : 0.. N-1) {
        coord_to_part[i]!COMMIT;
    }
    goto collect_acks;

abort:
    aborted = true;
    for (i : 0.. N-1) {
        coord_to_part[i]!ABORT;
    }

collect_acks:
    do
    :: part_to_coord?ACK(i) -> acks++
    :: acks == N -> break
    od;
}

proctype Participant(byte id) {
    mtype msg;

    coord_to_part[id]?msg;
    if
    :: msg == PREPARE ->
        if
        :: part_to_coord!VOTE_YES(id)
        :: part_to_coord!VOTE_NO(id) /* nondeterministic failure */
        fi
    :: else -> skip
    fi;

    coord_to_part[id]?msg;
    if
    :: msg == COMMIT -> part_to_coord!ACK(id)
    :: msg == ABORT -> part_to_coord!ACK(id)
    fi;
}

init {
    atomic {
        run Coordinator();
        byte i;
        for (i : 0.. N-1) {
            run Participant(i);
        }
    }
}

/* LTL Properties */
/* Safety: never both commit and abort */
ltl safety { []!(decided && aborted) }

/* Liveness: if all vote yes, eventually decide commit */
ltl liveness { (votes == N) -> <>(decided) }
'''

def write_promela(dir: Path, name: str = "model.pml") -> Path:
    pml = dir / name
    pml.write_text(PROMELA_2PC.strip())
    return pml

def run_spin(pml_path: Path, check_ltl: str = None, bound: int = None) -> Dict[str, Any]:
    """Run Spin verifier. Optionally check specific LTL or bound depth."""
    workdir = pml_path.parent

    # 1. Generate verifier: spin -a model.pml
    args = ["spin", "-a"]
    if check_ltl:
        args.extend(["-N", check_ltl]) # check named LTL
    args.append(pml_path.name)

    res = subprocess.run(args, cwd=workdir, capture_output=True, text=True)
    if res.returncode!= 0:
        return {"error": f"spin -a failed: {res.stderr}", "raw": res.stdout + res.stderr}

    # 2. Compile pan.c
    compile_args = ["gcc", "-DMEMLIM=2048", "-O2", "-DXUSAFE", "-o", "pan", "pan.c"]
    if bound:
        compile_args.extend(["-DBITSTATE", f"-DVECTORSZ={bound}"])

    res = subprocess.run(compile_args, cwd=workdir, capture_output=True, text=True)
    if res.returncode!= 0:
        return {"error": f"gcc failed: {res.stderr}", "raw": res.stdout}

    # 3. Run pan
    run_args = ["./pan", "-m10000"] # max depth 10k
    res = subprocess.run(run_args, cwd=workdir, capture_output=True, text=True, timeout=60)
    return parse_spin_output(res.stdout + res.stderr, res.returncode)

def parse_spin_output(out: str, code: int) -> Dict[str, Any]:
    result = {
        "returncode": code,
        "states": 0,
        "depth": 0,
        "errors": 0,
        "violated": [],
        "trail": False,
        "raw": out
    }

    m = re.search(r"State-vector \d+ byte, depth reached (\d+), errors: (\d+)", out)
    if m:
        result["depth"] = int(m.group(1))
        result["errors"] = int(m.group(2))

    m = re.search(r"(\d+) states, stored", out)
    if m:
        result["states"] = int(m.group(1))

    if "assertion violated" in out or "invalid end state" in out or "ltl" in out and "violated" in out:
        result["violated"].append("Property violated")

    if "error:" in out.lower():
        result["errors"] = 1

    if "pan: wrote" in out and ".trail" in out:
        result["trail"] = True

    return result

def replay_trail(pml_path: Path) -> str:
    """Spin -t -p generates a readable error trail."""
    workdir = pml_path.parent
    res = subprocess.run(
        ["spin", "-t", "-p", pml_path.name],
        cwd=workdir, capture_output=True, text=True
    )
    return res.stdout

def gen_state_graph(pml_path: Path, out_dot: Path):
    """Generate state space as DOT for visualization."""
    workdir = pml_path.parent
    subprocess.run(["spin", "-DCHECK", "-DSPACE", pml_path.name], cwd=workdir)
    # pan --dot generates dot output
    with open(out_dot, "w") as f:
        subprocess.run(["./pan", "-D"], cwd=workdir, stdout=f)

def main():
    with tempfile.TemporaryDirectory() as td:
        tmpdir = Path(td)
        pml = write_promela(tmpdir)
        print(f"Wrote Promela model to {pml}")

        # 1. Syntax check
        syntax = subprocess.run(["spin", "-a", pml.name], cwd=tmpdir, capture_output=True, text=True)
        if syntax.returncode!= 0:
            print("Spin syntax error:\n", syntax.stderr)
            sys.exit(1)
        print("Spin: syntax OK")

        # 2. Check safety LTL
        print("\n=== Checking safety: []!(decided && aborted) ===")
        res = run_spin(pml, check_ltl="safety")
        print(f"States: {res['states']}, Depth: {res['depth']}, Errors: {res['errors']}")

        if res["errors"] > 0:
            print("ERROR: Safety violated")
            trail = replay_trail(pml)
            print("\nCounterexample trail:\n", "\n".join(trail.splitlines()[:50]))
            sys.exit(2)
        else:
            print("PASS: Safety holds")

        # 3. Check liveness
        print("\n=== Checking liveness: (votes == N) -> <>(decided) ===")
        res_live = run_spin(pml, check_ltl="liveness")
        print(f"States: {res_live['states']}, Errors: {res_live['errors']}")
        if res_live["errors"] > 0:
            print("WARNING: Liveness violated. Possible if coordinator crashes.")
        else:
            print("PASS: Liveness holds for this model")

        # 4. Generate state graph for small N
        if "N 3" in PML and res["states"] < 5000:
            dot_path = tmpdir / "states.dot"
            gen_state_graph(pml, dot_path)
            print(f"\nState graph: {dot_path}. Render with: dot -Tpng {dot_path} -o states.png")

if __name__ == "__main__":
    main()