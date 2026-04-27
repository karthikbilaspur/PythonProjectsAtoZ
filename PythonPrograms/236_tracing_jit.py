#!/usr/bin/env python3
import sys
from enum import Enum, auto
from collections import defaultdict

# ==================== Bytecode VM ====================
class Op(Enum):
    LOAD_CONST = auto()
    LOAD_VAR = auto()
    STORE_VAR = auto()
    ADD = auto()
    SUB = auto()
    MUL = auto()
    LT = auto() # less than
    JUMP_IF_FALSE = auto()
    JUMP = auto()
    PRINT = auto()
    HALT = auto()

class Frame:
    def __init__(self, bytecode, consts):
        self.bytecode = bytecode # list of (op, arg)
        self.consts = consts
        self.vars = {}
        self.pc = 0
        self.stack = []

    def fetch(self):
        if self.pc >= len(self.bytecode):
            return Op.HALT, 0
        op, arg = self.bytecode[self.pc]
        self.pc += 1
        return op, arg

# ==================== Trace & JIT ====================
class GuardFailed(Exception):
    """Thrown when a guard in a compiled trace fails"""
    pass

class Trace:
    def __init__(self, start_pc):
        self.start_pc = start_pc
        self.ops = [] # list of (op, args) in trace
        self.guards = [] # (pc, expected_value) for jumps

    def record_op(self, op, *args):
        self.ops.append((op, args))

    def record_guard(self, pc, val):
        self.guards.append((pc, val))
        self.ops.append(('guard', (pc, val)))

class TraceCompiler:
    """Compile a trace to Python code and eval it for speed"""
    def __init__(self, trace, consts):
        self.trace = trace
        self.consts = consts

    def compile(self):
        # Simple compilation: unroll the trace into a Python function
        # Real PyPy generates machine code, we generate Python bytecode
        lines = [
            "def jitted_trace(frame):",
            " stack = frame.stack",
            " vars = frame.vars",
            " consts = frame.consts",
            " try:",
        ]
        for op, args in self.trace.ops:
            if op == Op.LOAD_CONST:
                idx = args[0]
                lines.append(f" stack.append(consts[{idx}]) # LOAD_CONST {self.consts[idx]}")
            elif op == Op.LOAD_VAR:
                name = args[0]
                lines.append(f" stack.append(vars['{name}']) # LOAD_VAR {name}")
            elif op == Op.STORE_VAR:
                name = args[0]
                lines.append(f" vars['{name}'] = stack.pop() # STORE_VAR {name}")
            elif op == Op.ADD:
                lines.append(" b = stack.pop(); a = stack.pop(); stack.append(a + b) # ADD")
            elif op == Op.SUB:
                lines.append(" b = stack.pop(); a = stack.pop(); stack.append(a - b) # SUB")
            elif op == Op.LT:
                lines.append(" b = stack.pop(); a = stack.pop(); stack.append(1 if a < b else 0) # LT")
            elif op == 'guard':
                pc, val = args[0]
                lines.append(f" if stack[-1]!= {val}: raise GuardFailed() # guard at {pc}")
            elif op == Op.JUMP:
                # In a trace, jumps back to start are implicit loop
                lines.append(" continue # JUMP back to trace start")
            else:
                lines.append(f" # skip {op}")

        lines.append(" except GuardFailed:")
        lines.append(" return False # trace exit")
        lines.append(" return True # stay in trace")

        code_str = "\n".join(lines)
        # print("=== Compiled trace ===\n", code_str)
        namespace = {'GuardFailed': GuardFailed}
        exec(code_str, namespace)
        return namespace['jitted_trace']

class MetaTracingJIT:
    HOT_THRESHOLD = 3 # how many times a loop must run to trigger tracing

    def __init__(self):
        self.counters = defaultdict(int) # pc -> count
        self.traces = {} # start_pc -> compiled_trace_func
        self.tracing = None # current Trace object or None

    def run(self, frame):
        while True:
            pc = frame.pc

            # 1. If we have a compiled trace for this PC, try to enter it
            if pc in self.traces and self.tracing is None:
                if self.enter_trace(frame, pc):
                    continue # trace looped, stay in JIT

            op, arg = frame.fetch()
            if op == Op.HALT:
                break

            # 2. Hot loop detection: JUMP backwards = loop
            if op == Op.JUMP and arg < pc:
                self.counters[arg] += 1
                if self.counters[arg] == self.HOT_THRESHOLD and arg not in self.traces:
                    print(f"[JIT] Hot loop detected at pc={arg}, start tracing")
                    self.tracing = Trace(arg)

            # 3. If tracing, record the op
            if self.tracing is not None:
                self.maybe_record(op, arg, frame, pc)

            # 4. Interpret the op
            self.interp_one(frame, op, arg)

            # 5. If we traced a full loop, compile it
            if self.tracing and op == Op.JUMP and arg == self.tracing.start_pc:
                print(f"[JIT] Trace complete for pc={arg}, compiling...")
                compiler = TraceCompiler(self.tracing, frame.consts)
                self.traces[arg] = compiler.compile()
                self.tracing = None

    def enter_trace(self, frame, start_pc):
        """Run compiled trace. Return True if we should keep looping in JIT"""
        trace_func = self.traces[start_pc]
        frame.pc = start_pc
        stayed_in_trace = trace_func(frame)
        if not stayed_in_trace:
            print(f"[JIT] Guard failed, exiting trace at pc={frame.pc}")
        return stayed_in_trace

    def maybe_record(self, op, arg, frame, pc):
        """Record ops into current trace, add guards for conditionals"""
        if op == Op.JUMP_IF_FALSE:
            # Guard: we assume the branch we took this time is the hot path
            val = frame.stack[-1]
            self.tracing.record_guard(pc, val)
        elif op == Op.JUMP and arg == self.tracing.start_pc:
            self.tracing.record_op(Op.JUMP, arg)
        elif op not in {Op.HALT, Op.PRINT}: # skip side effects for this demo
            self.tracing.record_op(op, arg)

    def interp_one(self, frame, op, arg):
        s = frame.stack
        if op == Op.LOAD_CONST:
            s.append(frame.consts[arg])
        elif op == Op.LOAD_VAR:
            s.append(frame.vars[arg])
        elif op == Op.STORE_VAR:
            frame.vars[arg] = s.pop()
        elif op == Op.ADD:
            b, a = s.pop(), s.pop()
            s.append(a + b)
        elif op == Op.SUB:
            b, a = s.pop(), s.pop()
            s.append(a - b)
        elif op == Op.MUL:
            b, a = s.pop(), s.pop()
            s.append(a * b)
        elif op == Op.LT:
            b, a = s.pop(), s.pop()
            s.append(1 if a < b else 0)
        elif op == Op.JUMP_IF_FALSE:
            val = s.pop()
            if not val:
                frame.pc = arg
        elif op == Op.JUMP:
            frame.pc = arg
        elif op == Op.PRINT:
            print("Output:", s.pop())

# ==================== Demo ====================
def main():
    # Program: sum = 0; i = 0; while i < 100000: sum += i; i += 1; print sum
    # Bytecode with explicit loop back-edge at pc=12
    consts = [0, 1, 100000]
    bytecode = [
        (Op.LOAD_CONST, 0), # 0: 0
        (Op.STORE_VAR, 'sum'),# 1: sum = 0
        (Op.LOAD_CONST, 0), # 2: 0
        (Op.STORE_VAR, 'i'), # 3: i = 0
        (Op.LOAD_VAR, 'i'), # 4: loop start
        (Op.LOAD_CONST, 2), # 5: 100000
        (Op.LT, 0), # 6: i < 100000
        (Op.JUMP_IF_FALSE, 16),# 7: if false goto end
        (Op.LOAD_VAR, 'sum'), # 8: sum
        (Op.LOAD_VAR, 'i'), # 9: i
        (Op.ADD, 0), # 10: sum + i
        (Op.STORE_VAR, 'sum'),# 11: sum =
        (Op.LOAD_VAR, 'i'), # 12: i
        (Op.LOAD_CONST, 1), # 13: 1
        (Op.ADD, 0), # 14: i + 1
        (Op.STORE_VAR, 'i'), # 15: i =
        (Op.JUMP, 4), # 16: goto loop start
        (Op.LOAD_VAR, 'sum'), # 17: end: load sum
        (Op.PRINT, 0), # 18: print
        (Op.HALT, 0), # 19: halt
    ]

    frame = Frame(bytecode, consts)
    jit = MetaTracingJIT()
    jit.run(frame)

if __name__ == "__main__":
    main()