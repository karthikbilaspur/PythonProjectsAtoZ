"""
209_raft_snapshot.py - Log compaction + snapshotting for Raft

When log grows, leader takes snapshot of state machine, discards old log entries.
Sends InstallSnapshot RPC to lagging followers. Followers replace log + state.
Run: python 209_raft_snapshot.py
"""
import json
import copy
from dataclasses import dataclass
from typing import List, Dict, Any, Optional, Tuple

# --- 1. State Machine: simple KV store ---
class KVStateMachine:
    def __init__(self):
        self.store: Dict[str, int] = {}

    def apply(self, cmd: Dict[str, Any]):
        """Apply log entry. cmd = {op:set/inc, k:key, v:val}"""
        if cmd["op"] == "set":
            self.store[cmd["k"]] = cmd["v"]
        elif cmd["op"] == "inc":
            self.store[cmd["k"]] = self.store.get(cmd["k"], 0) + cmd["v"]

    def snapshot(self) -> bytes:
        """Serialize state for InstallSnapshot."""
        return json.dumps(self.store).encode()

    def restore(self, data: bytes):
        """Load state from snapshot."""
        self.store = json.loads(data.decode())

# --- 2. Log Entry + Snapshot metadata ---
@dataclass
class LogEntry:
    term: int
    index: int
    cmd: Dict[str, Any]

@dataclass
class Snapshot:
    last_included_index: int
    last_included_term: int
    data: bytes # serialized state machine

# --- 3. Raft Node with snapshotting ---
class RaftNode:
    def __init__(self, node_id: int):
        self.id = node_id
        self.term = 0
        self.log: List[LogEntry] = [LogEntry(0, 0, {})] # index 0 dummy
        self.commit_index = 0
        self.last_applied = 0
        self.sm = KVStateMachine()

        # Snapshot: everything up to last_included_index is compacted
        self.snapshot: Optional[Snapshot] = None
        self.snapshot_threshold = 100 # compact when log > 100 entries

    def last_log_index(self) -> int:
        return self.snapshot.last_included_index if self.snapshot else 0 + len(self.log) - 1

    def last_log_term(self) -> int:
        if not self.snapshot or len(self.log) > 1:
            return self.log[-1].term
        return self.snapshot.last_included_term

    def append_entry(self, term: int, cmd: Dict[str, Any]):
        """Leader: append to log."""
        idx = self.last_log_index() + 1
        self.log.append(LogEntry(term, idx, cmd))

    def apply_committed(self):
        """Apply log entries to state machine up to commit_index."""
        base = self.snapshot.last_included_index if self.snapshot else 0
        while self.last_applied < self.commit_index:
            self.last_applied += 1
            log_idx = self.last_applied - base
            if 0 < log_idx < len(self.log):
                self.sm.apply(self.log[log_idx].cmd)

    def take_snapshot(self):
        """Leader: compact log up to commit_index."""
        if self.commit_index == 0 or self.commit_index <= (self.snapshot.last_included_index if self.snapshot else 0):
            return
        # 1. Persist state machine
        data = self.sm.snapshot()
        last_idx = self.commit_index
        last_term = self.log[last_idx - (self.snapshot.last_included_index if self.snapshot else 0)].term

        # 2. Discard log up to last_idx
        base = self.snapshot.last_included_index if self.snapshot else 0
        keep_from = last_idx - base + 1
        self.log = self.log[keep_from:] # keep uncommitted entries
        if not self.log: self.log = [LogEntry(last_term, last_idx, {})] # dummy

        self.snapshot = Snapshot(last_idx, last_term, data)
        print(f"Node{self.id} snapshot at idx={last_idx}, log size={len(self.log)-1}")

    # --- 4. RPC: InstallSnapshot ---
    def install_snapshot(self, term: int, leader_id: int, snap: Snapshot) -> bool:
        """Follower: replace state + truncate log."""
        if term < self.term: return False
        self.term = term
        # If existing log has entry at snap.index with same term, keep suffix
        base = self.snapshot.last_included_index if self.snapshot else 0
        if len(self.log) > 1 and snap.last_included_index - base < len(self.log):
            if self.log[snap.last_included_index - base].term == snap.last_included_term:
                # Keep log after snapshot
                self.log = self.log[snap.last_included_index - base + 1:]
            else:
                self.log = [LogEntry(snap.last_included_term, snap.last_included_index, {})]
        else:
            self.log = [LogEntry(snap.last_included_term, snap.last_included_index, {})]

        self.snapshot = snap
        self.sm.restore(snap.data)
        self.last_applied = snap.last_included_index
        self.commit_index = snap.last_included_index
        print(f"Node{self.id} installed snapshot idx={snap.last_included_index}")
        return True

    def maybe_snapshot(self):
        """Auto snapshot if log too long."""
        base = self.snapshot.last_included_index if self.snapshot else 0
        if self.commit_index - base > self.snapshot_threshold:
            self.take_snapshot()

# --- 5. Demo: leader replicates, snapshots, follower installs ---
def demo():
    leader = RaftNode(0)
    follower = RaftNode(1)

    # Leader appends 150 commands
    for i in range(150):
        leader.append_entry(term=1, cmd={"op": "inc", "k": f"user{i%10}", "v": 1})
        leader.commit_index = i + 1
        leader.apply_committed()
        if i % 50 == 0: leader.maybe_snapshot()

    print("Leader state:", leader.sm.store, "log_len:", len(leader.log)-1)

    # Follower is behind. Leader sends snapshot
    snap = leader.snapshot
    follower.install_snapshot(leader.term, 0, snap)
    # Send remaining log entries after snapshot
    print("Follower state:", follower.sm.store, "log_len:", len(follower.log)-1)

    # Continue replicating
    leader.append_entry(1, {"op": "set", "k": "user0", "v": 999})
    leader.commit_index += 1
    leader.apply_committed()
    # In real Raft: send AppendEntries. Here manual:
    entry = leader.log[-1]
    follower.log.append(entry)
    follower.commit_index = leader.commit_index
    follower.apply_committed()
    print("After catch-up, follower user0:", follower.sm.store["user0"])

if __name__ == "__main__":
    demo()