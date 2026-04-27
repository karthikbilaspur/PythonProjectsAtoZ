"""
188_compiler_frontend.py - Compiler Frontend: Lexer + Parser + AST

Toy language grammar:
program -> stmt*
stmt -> 'let' ID '=' expr | 'print' expr
expr -> term (('+'|'-') term)*
term -> factor (('*'|'/') factor)*
factor -> NUMBER | ID | '(' expr ')'

Run: python 188_compiler_frontend.py
Example input: let x = 2 + 3 * 4; print x + 1;
"""
import re
from dataclasses import dataclass
from typing import List, Union

# --- AST Nodes ---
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

Expr = Union[Num, Var, BinOp]
Stmt = Union[Let, Print]

# --- Lexer: string -> tokens ---
TOKEN_SPEC = [
    ('NUMBER', r'\d+'),
    ('ID', r'[a-zA-Z_]\w*'),
    ('OP', r'[+\-*/=()]'),
    ('SEMI', r';'),
    ('SKIP', r'[ \t\n]+'),
    ('MISMATCH', r'.'),
]
TOKEN_RE = re.compile('|'.join(f'(?P<{n}>{p})' for n, p in TOKEN_SPEC))

def lex(src: str) -> List[tuple]:
    """Return list of (type, value) tokens. Skips whitespace."""
    tokens = []
    for mo in TOKEN_RE.finditer(src):
        kind = mo.lastgroup
        val = mo.group()
        if kind == 'SKIP': continue
        if kind == 'MISMATCH': raise SyntaxError(f'Unexpected {val!r}')
        if kind == 'NUMBER': val = int(val)
        tokens.append((kind, val))
    return tokens

# --- Parser: tokens -> AST using recursive descent ---
class Parser:
    def __init__(self, tokens): self.toks = tokens; self.pos = 0

    def peek(self): return self.toks[self.pos] if self.pos < len(self.toks) else ('EOF', '')
    def eat(self, kind=None, val=None):
        tok = self.peek()
        if kind and tok[0]!= kind: raise SyntaxError(f'Expected {kind}, got {tok}')
        if val and tok[1]!= val: raise SyntaxError(f'Expected {val}, got {tok}')
        self.pos += 1; return tok

    def parse(self) -> List[Stmt]:
        stmts = []
        while self.peek()[0]!= 'EOF':
            stmts.append(self.stmt())
        return stmts

    def stmt(self) -> Stmt:
        if self.peek()[1] == 'let':
            self.eat(val='let'); name = self.eat('ID')[1]; self.eat('OP', '='); e = self.expr(); self.eat('SEMI')
            return Let(name, e)
        elif self.peek()[1] == 'print':
            self.eat(val='print'); e = self.expr(); self.eat('SEMI')
            return Print(e)
        else: raise SyntaxError(f'Unknown stmt: {self.peek()}')

    def expr(self) -> Expr:
        """expr -> term (('+'|'-') term)*"""
        node = self.term()
        while self.peek()[1] in ('+', '-'):
            op = self.eat('OP')[1]
            node = BinOp(node, op, self.term())
        return node

    def term(self) -> Expr:
        """term -> factor (('*'|'/') factor)*"""
        node = self.factor()
        while self.peek()[1] in ('*', '/'):
            op = self.eat('OP')[1]
            node = BinOp(node, op, self.factor())
        return node

    def factor(self) -> Expr:
        """factor -> NUMBER | ID | '(' expr ')'"""
        tok = self.peek()
        if tok[0] == 'NUMBER': return Num(self.eat('NUMBER')[1])
        if tok[0] == 'ID': return Var(self.eat('ID')[1])
        if tok[1] == '(':
            self.eat('OP', '('); e = self.expr(); self.eat('OP', ')'); return e
        raise SyntaxError(f'Unexpected token {tok}')

def pretty(node, indent=0):
    """Pretty print AST with indent"""
    pad = ' ' * indent
    if isinstance(node, list):
        return '\n'.join(pretty(n, indent) for n in node)
    if isinstance(node, Num): return f'{pad}Num({node.value})'
    if isinstance(node, Var): return f'{pad}Var({node.name})'
    if isinstance(node, BinOp):
        return f'{pad}BinOp({node.op})\n{pretty(node.left, indent+1)}\n{pretty(node.right, indent+1)}'
    if isinstance(node, Let):
        return f'{pad}Let {node.name} =\n{pretty(node.expr, indent+1)}'
    if isinstance(node, Print):
        return f'{pad}Print\n{pretty(node.expr, indent+1)}'
    return f'{pad}{node}'

# --- Demo ---
if __name__ == "__main__":
    src = """
    let x = 2 + 3 * 4;
    let y = (10 - 2) / 4;
    print x + y;
    """
    print("Source:\n", src)
    tokens = lex(src)
    print("\nTokens:", tokens)
    ast = Parser(tokens).parse()
    print("\nAST:\n", pretty(ast))