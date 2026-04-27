"""
189_bytecode_vm.py - Stack-based Bytecode VM

Compiles toy language AST to bytecode, then executes on a stack VM.
Opcodes: LOAD_CONST, LOAD_VAR, STORE_VAR, ADD, SUB, MUL, DIV, PRINT, HALT
Run: python 189_bytecode_vm.py
"""
from dataclasses import dataclass
from enum import Enum, auto
from typing import List, Any

# --- AST from 188_compiler_frontend.py ---
@dataclass
class Num: value: int
@dataclass
class Var: name: str
@dataclass
class BinOp: left: 'Expr'; op: str; right: 'Expr'
@dataclass
class Let: name: str; expr: 'Expr'
@dataclass
class Print: expr: 'Expr'

# --- Bytecode Opcodes ---
class Op(Enum):
    LOAD_CONST = auto() # push constant onto stack
    LOAD_VAR = auto() # push var value onto stack
    STORE_VAR = auto() # pop stack, store in var
    ADD = auto() # pop b, pop a, push a+b
    SUB = auto() # pop b, pop a, push a-b
    MUL = auto() # pop b, pop a, push a*b
    DIV = auto() # pop b, pop a, push a//b
    PRINT = auto() # pop stack, print it
    HALT = auto() # stop execution

@dataclass
class Instr:
    op: Op
    arg: Any = None # constant value or var name

# --- Compiler: AST -> Bytecode ---
class Compiler:
    def __init__(self):
        self.code: List[Instr] = []

    def compile(self, stmts: List) -> List[Instr]:
        for s in stmts: self.stmt(s)
        self.code.append(Instr(Op.HALT))
        return self.code

    def stmt(self, s):
        if isinstance(s, Let):
            self.expr(s.expr)
            self.code.append(Instr(Op.STORE_VAR, s.name))
        elif isinstance(s, Print):
            self.expr(s.expr)
            self.code.append(Instr(Op.PRINT))
        else: raise TypeError(f"Unknown stmt {s}")

    def expr(self, e):
        if isinstance(e, Num):
            self.code.append(Instr(Op.LOAD_CONST, e.value))
        elif isinstance(e, Var):
            self.code.append(Instr(Op.LOAD_VAR, e.name))
        elif isinstance(e, BinOp):
            self.expr(e.left) # push left
            self.expr(e.right) # push right
            op_map = {'+': Op.ADD, '-': Op.SUB, '*': Op.MUL, '/': Op.DIV}
            self.code.append(Instr(op_map[e.op]))
        else: raise TypeError(f"Unknown expr {e}")

# --- Stack VM: executes bytecode ---
class VM:
    def __init__(self, code: List[Instr]):
        self.code = code
        self.stack: List[int] = []
        self.vars: dict = {} # global variables
        self.pc = 0 # program counter

    def run(self):
        """Fetch-decode-execute loop"""
        while self.pc < len(self.code):
            ins = self.code[self.pc]
            self.pc += 1

            if ins.op == Op.LOAD_CONST:
                self.stack.append(ins.arg)
            elif ins.op == Op.LOAD_VAR:
                if ins.arg not in self.vars:
                    raise NameError(f"Undefined variable {ins.arg}")
                self.stack.append(self.vars[ins.arg])
            elif ins.op == Op.STORE_VAR:
                self.vars[ins.arg] = self.stack.pop()
            elif ins.op == Op.ADD:
                b, a = self.stack.pop(), self.stack.pop()
                self.stack.append(a + b)
            elif ins.op == Op.SUB:
                b, a = self.stack.pop(), self.stack.pop()
                self.stack.append(a - b)
            elif ins.op == Op.MUL:
                b, a = self.stack.pop(), self.stack.pop()
                self.stack.append(a * b)
            elif ins.op == Op.DIV:
                b, a = self.stack.pop(), self.stack.pop()
                self.stack.append(a // b) # integer div
            elif ins.op == Op.PRINT:
                print(self.stack.pop())
            elif ins.op == Op.HALT:
                break
            else:
                raise RuntimeError(f"Unknown opcode {ins.op}")

def disasm(code: List[Instr]):
    """Pretty print bytecode"""
    for i, ins in enumerate(code):
        arg = f" {ins.arg}" if ins.arg is not None else ""
        print(f"{i:04d} {ins.op.name}{arg}")

# --- Demo: compile + run ---
if __name__ == "__main__":
    # AST for: let x = 2 + 3 * 4; let y = (10 - 2) / 4; print x + y;
    ast = [
        Let("x", BinOp(Num(2), '+', BinOp(Num(3), '*', Num(4)))),
        Let("y", BinOp(BinOp(Num(10), '-', Num(2)), '/', Num(4))),
        Print(BinOp(Var("x"), '+', Var("y")))
    ]

    print("=== AST ===")
    for s in ast: print(s)

    print("\n=== Bytecode ===")
    code = Compiler().compile(ast)
    disasm(code)

    print("\n=== VM Output ===")
    VM(code).run()
    # Expected: 2 + 3*4 = 14, (10-2)/4 = 2, print 14+2 = 16