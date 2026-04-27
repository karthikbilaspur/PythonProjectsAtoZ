"""
204_paxos_variant.py - Multi-Paxos for replicated state machine

Multi-Paxos: Run Paxos once to elect leader (Phase1), then use that ballot
for all log slots (Phase2 only). Achieves linearizable log replication.
Run: python 204_paxos_variant.py
Simulates 3 nodes, leader proposes commands, all apply in order.
"""
import asyncio
import random
from dataclasses import dataclass
from typing import Dict, List, Tuple, Any, Optional

# --- 1. Messages ---
@dataclass
class Prepare: ballot: int
@dataclass
class Promise: ballot: int; accepted: Dict[int, Tuple[int, Any]] # slot -> (ballot, cmd)
@dataclass
class Accept: ballot: int; slot: int; cmd: Any
@dataclass
class Accepted: ballot: int; slot: int; node: int
@dataclass
class Learn: slot: int; cmd: Any # leader broadcasts chosen value

# --- 2. Paxos Node: Proposer + Acceptor + Learner ---
class PaxosNode:
    def __init__(self, node_id: int, peers: List[int]):
        self.id = node_id
        self.peers = peers # includes self
        self.majority = len(peers) // 2 + 1

        # Acceptor state: persists per slot
        self.ballot: int = 0 # highest promised ballot
        self.accepted: Dict[int, Tuple[int, Any]] = {} # slot -> (ballot, cmd)

        # Proposer state: leader only
        self.is_leader = False
        self.leader_ballot: int = 0
        self.next_slot: int = 0 # next slot to propose

        # Learner state: replicated log
        self.log: Dict[int, Any] = {} # slot -> committed cmd
        self.commit_index: int = -1

        self.inbox: asyncio.Queue = asyncio.Queue()
        self.outbox: Dict[int, asyncio.Queue] = {} # node_id -> queue

    def connect(self, all_nodes: Dict[int, 'PaxosNode']):
        self.outbox = {n: node.inbox for n, node in all_nodes.items()}

    async def send(self, to: int, msg: Any):
        await self.outbox[to].put((self.id, msg))

    async def broadcast(self, msg: Any, exclude_self=False):
        for p in self.peers:
            if exclude_self and p == self.id: continue
            await self.send(p, msg)

    # --- 3. Phase 1: Become leader ---
    async def prepare(self):
        """Send Prepare(ballot) to all. Collect Promise from majority."""
        self.leader_ballot = self.ballot + 1 + self.id # unique ballot
        self.ballot = self.leader_ballot
        promises: List[Promise] = []
        await self.broadcast(Prepare(self.leader_ballot))

        # Wait for majority
        while len(promises) < self.majority:
            _, msg = await self.inbox.get()
            if isinstance(msg, Promise) and msg.ballot == self.leader_ballot:
                promises.append(msg)

        # Adopt any previously accepted values for each slot
        for prom in promises:
            for slot, (b, cmd) in prom.accepted.items():
                if slot not in self.accepted or b > self.accepted[slot][0]:
                    self.accepted[slot] = (b, cmd)

        self.is_leader = True
        print(f"Node{self.id} became leader ballot={self.leader_ballot}")

    # --- 4. Phase 2: Replicate command ---
    async def propose(self, cmd: Any) -> int:
        """Leader: assign slot, send Accept, wait for majority Accepted."""
        if not self.is_leader:
            raise RuntimeError("Not leader")
        slot = self.next_slot
        self.next_slot += 1

        # If slot already had value from Phase1, must propose that
        if slot in self.accepted:
            _, cmd = self.accepted[slot]

        accepted_count = 0
        await self.broadcast(Accept(self.leader_ballot, slot, cmd))

        while accepted_count < self.majority:
            _, msg = await self.inbox.get()
            if isinstance(msg, Accepted) and msg.ballot == self.leader_ballot and msg.slot == slot:
                accepted_count += 1

        # Chosen! Tell learners
        await self.broadcast(Learn(slot, cmd))
        return slot

    # --- 5. Message handler: Acceptor + Learner roles ---
    async def run(self):
        while True:
            sender, msg = await self.inbox.get()

            if isinstance(msg, Prepare):
                if msg.ballot > self.ballot:
                    self.ballot = msg.ballot
                    await self.send(sender, Promise(self.ballot, self.accepted.copy()))

            elif isinstance(msg, Accept):
                if msg.ballot >= self.ballot: # accept equal or higher
                    self.ballot = msg.ballot
                    self.accepted[msg.slot] = (msg.ballot, msg.cmd)
                    await self.send(sender, Accepted(msg.ballot, msg.slot, self.id))

            elif isinstance(msg, Learn):
                self.log[msg.slot] = msg.cmd
                if msg.slot > self.commit_index:
                    self.commit_index = msg.slot
                    print(f"Node{self.id} applied slot{msg.slot}: {msg.cmd}")

# --- 6. Demo: 3 nodes, one leader, replicate commands ---
async def main():
    nodes = {i: PaxosNode(i, [0, 1, 2]) for i in range(3)}
    for n in nodes.values(): n.connect(nodes)

    # Start all node loops
    tasks = [asyncio.create_task(n.run()) for n in nodes.values()]

    # Node 0 becomes leader
    leader = nodes[0]
    await leader.prepare()

    # Propose commands
    for cmd in ["X=1", "Y=2", "X=X+1"]:
        slot = await leader.propose(cmd)
        await asyncio.sleep(0.01) # let logs propagate

    await asyncio.sleep(0.1)
    for t in tasks: t.cancel()
    print("Final logs:", {i: n.log for i, n in nodes.items()})

if __name__ == "__main__":
    asyncio.run(main())