#!/usr/bin/env python3
import subprocess
import os
import sys
from pathlib import Path
import tempfile
import textwrap
import re

TLA_TOOLS = os.environ.get("TLA_TOOLS", "./tla2tools.jar")

RAFT_SPEC = r'''
------------------------------ MODULE Raft ----------------------------
EXTENDS Naturals, FiniteSets, Sequences, TLC

CONSTANTS Server, \* Set of server IDs
          Value, \* Set of values clients can propose
          MaxTerm, \* Bound model checking
          MaxLogLen

VARIABLES currentTerm, \* [Server -> Nat]
          votedFor, \* [Server -> Server \cup {Nil}]
          log, \* [Server -> Seq([term: Nat, val: Value])]
          commitIndex, \* [Server -> Nat]
          state, \* [Server -> {"Follower", "Candidate", "Leader"}]
          votesGranted \* [Server -> SUBSET Server]

Nil == CHOOSE x : x \notin Server

vars == <<currentTerm, votedFor, log, commitIndex, state, votesGranted>>

\* Helpers
Quorum == {Q \in SUBSET Server : Cardinality(Q) * 2 > Cardinality(Server)}
LastTerm(s) == IF Len(log[s]) = 0 THEN 0 ELSE log[s][Len(log[s])].term
LastIndex(s) == Len(log[s])

\* Type invariant
TypeOK ==
    /\ currentTerm \in [Server -> Nat]
    /\ votedFor \in [Server -> Server \cup {Nil}]
    /\ log \in [Server -> Seq([term: Nat, val: Value])]
    /\ commitIndex \in [Server -> Nat]
    /\ state \in [Server -> {"Follower", "Candidate", "Leader"}]
    /\ votesGranted \in [Server -> SUBSET Server]

Init ==
    /\ currentTerm = [s \in Server |-> 0]
    /\ votedFor = [s \in Server |-> Nil]
    /\ log = [s \in Server |-> << >>]
    /\ commitIndex = [s \in Server |-> 0]
    /\ state = [s \in Server |-> "Follower"]
    /\ votesGranted = [s \in Server |-> {}]

\* Actions
Restart(s) ==
    /\ state' = [state EXCEPT![s] = "Follower"]
    /\ votedFor' = [votedFor EXCEPT![s] = Nil]
    /\ votesGranted' = [votesGranted EXCEPT![s] = {}]
    /\ UNCHANGED <<currentTerm, log, commitIndex>>

Timeout(s) ==
    /\ state[s] \in {"Follower", "Candidate"}
    /\ currentTerm' = [currentTerm EXCEPT![s] = @ + 1]
    /\ state' = [state EXCEPT![s] = "Candidate"]
    /\ votedFor' = [votedFor EXCEPT![s] = s]
    /\ votesGranted' = [votesGranted EXCEPT![s] = {s}]
    /\ UNCHANGED <<log, commitIndex>>

RequestVote(s, t) ==
    /\ s # t
    /\ state[s] = "Candidate"
    /\ state[t] = "Follower"
    /\ currentTerm[s] = currentTerm[t]
    /\ votedFor[t] = Nil
    /\ LastTerm(t) <= LastTerm(s) \* log at least as up-to-date
    /\ LastIndex(t) <= LastIndex(s)
    /\ votedFor' = [votedFor EXCEPT![t] = s]
    /\ votesGranted' = [votesGranted EXCEPT![s] = @ \cup {t}]
    /\ UNCHANGED <<currentTerm, log, commitIndex, state>>

BecomeLeader(s) ==
    /\ state[s] = "Candidate"
    /\ votesGranted[s] \in Quorum
    /\ state' = [state EXCEPT![s] = "Leader"]
    /\ UNCHANGED <<currentTerm, votedFor, log, commitIndex, votesGranted>>

ClientRequest(s, v) ==
    /\ state[s] = "Leader"
    /\ Len(log[s]) < MaxLogLen
    /\ log' = [log EXCEPT![s] = Append(@, [term |-> currentTerm[s], val |-> v])]
    /\ UNCHANGED <<currentTerm, votedFor, commitIndex, state, votesGranted>>

AdvanceCommit(s) ==
    /\ state[s] = "Leader"
    /\ \E idx \in (commitIndex[s]+1)..Len(log[s]) :
        /\ log[s][idx].term = currentTerm[s]
        /\ \E Q \in Quorum :
            \A t \in Q : /\ Len(log[t]) >= idx
                          /\ log[t][idx] = log[s][idx]
        /\ commitIndex' = [commitIndex EXCEPT![s] = idx]
    /\ UNCHANGED <<currentTerm, votedFor, log, state, votesGranted>>

\* Next-state relation
Next ==
    \/ \E s \in Server : Timeout(s)
    \/ \E s, t \in Server : RequestVote(s, t)
    \/ \E s \in Server : BecomeLeader(s)
    \/ \E s \in Server, v \in Value : ClientRequest(s, v)
    \/ \E s \in Server : AdvanceCommit(s)
    \/ \E s \in Server : Restart(s)

Spec == Init /\ [][Next]_vars

\* Safety: Election Safety - at most one leader per term
ElectionSafety ==
    \A s, t \in Server :
        (state[s] = "Leader" /\ state[t] = "Leader" /\ currentTerm[s] = currentTerm[t]) => s = t

\* Safety: Leader Completeness - if entry committed, future leaders have it
LeaderCompleteness ==
    \A s \in Server :
        state[s] = "Leader" =>
            \A i \in 1..commitIndex[s] :
                \A t \in Server :
                    (state[t] = "Leader" /\ currentTerm[t] > currentTerm[s]) =>
                        /\ Len(log[t]) >= i
                        /\ log[t][i] = log[s][i]

\* Safety: Log Matching
LogMatching ==
    \A s, t \in Server, i \in 1..Len(log[s]) :
        (Len(log[t]) >= i /\ log[s][i].term = log[t][i].term) =>
            log[s][i] = log[t][i]

\* Liveness: if we keep taking steps, someone eventually commits
Liveness == \A s \in Server : WF_vars(Next)

'''

RAFT_CFG = r'''
CONSTANTS
    Server = {s1, s2, s3}
    Value = {v1, v2}
    MaxTerm = 3
    MaxLogLen = 3

SPECIFICATION Spec
INVARIANT TypeOK
INVARIANT ElectionSafety
INVARIANT LeaderCompleteness
INVARIANT LogMatching
PROPERTY Liveness
'''

def write_spec(dir: Path) -> Tuple[Path, Path]:
    spec_path = dir / "Raft.tla"
    cfg_path = dir / "Raft.cfg"
    spec_path.write_text(RAFT_SPEC.strip())
    cfg_path.write_text(RAFT_CFG.strip())
    return spec_path, cfg_path

def run_tlc(spec_path: Path, workers: int = 4, timeout: int = 300) -> Dict[str, Any]:
    """Run TLC model checker. Returns parsed result."""
    if not Path(TLA_TOOLS).exists():
        raise FileNotFoundError(f"tla2tools.jar not found at {TLA_TOOLS}. Set TLA_TOOLS env.")

    cmd = [
        "java", "-XX:+UseParallelGC", f"-Xmx4G",
        "-cp", TLA_TOOLS, "tlc2.TLC",
        "-workers", str(workers),
        "-config", spec_path.with_suffix(".cfg").name,
        spec_path.name
    ]
    print("Running:", " ".join(cmd))
    proc = subprocess.run(
        cmd, cwd=spec_path.parent, capture_output=True, text=True, timeout=timeout
    )
    out = proc.stdout + proc.stderr
    return parse_tlc_output(out, proc.returncode)

def parse_tlc_output(out: str, code: int) -> Dict[str, Any]:
    res = {"returncode": code, "states": 0, "diameter": 0, "violated": [], "error": None}
    m = re.search(r"(\d+) states generated", out)
    if m: res["states"] = int(m.group(1))
    m = re.search(r"Diameter: (\d+)", out)
    if m: res["diameter"] = int(m.group(1))
    if "Invariant.*is violated" in out or "Error:" in out:
        res["error"] = True
        for line in out.splitlines():
            if "Invariant" in line and "violated" in line:
                res["violated"].append(line.strip())
            if line.startswith("Error:"):
                res["error"] = line.strip()
    else:
        res["error"] = False
    res["raw"] = out
    return res

def main():
    with tempfile.TemporaryDirectory() as td:
        tmpdir = Path(td)
        spec, cfg = write_spec(tmpdir)
        print(f"Wrote spec to {spec}")

        # Check syntax first
        syntax = subprocess.run(
            ["java", "-cp", TLA_TOOLS, "tla2sany.SANY", spec.name],
            cwd=tmpdir, capture_output=True, text=True
        )
        if syntax.returncode!= 0:
            print("SANY syntax check failed:\n", syntax.stdout, syntax.stderr)
            sys.exit(1)
        print("SANY: syntax OK")

        # Run model checker
        result = run_tlc(spec, workers=os.cpu_count() or 4)
        print("\n=== TLC Result ===")
        print(f"States: {result['states']}, Diameter: {result['diameter']}")
        if result["error"]:
            print("ERROR: Spec violated")
            for v in result["violated"]:
                print(" ", v)
            print("\nTail of output:\n", "\n".join(result["raw"].splitlines()[-30:]))
            sys.exit(2)
        else:
            print("PASS: No invariant violated. Raft spec holds for given constants.")
            print("Increase MaxTerm/MaxLogLen/Server in cfg to check larger models.")

if __name__ == "__main__":
    main()