"""
197_sast_scanner.py - Static analysis tool to find SQLi in Python code

Uses ast to parse files, tracks tainted vars from request.args/input.
Flags cursor.execute() with string concat/f-strings using tainted data.
Run: python 197_sast_scanner.py target.py
     python 197_sast_scanner.py --dir./src
"""
import ast
import sys
import os
from typing import Set, Dict, List

# --- 1. Known taint sources: user-controlled input ---
TAINT_SOURCES = {
    ('request', 'args'), ('request', 'form'), ('request', 'json'),
    ('request', 'get'), ('flask', 'request'),
    ('input',), ('sys', 'argv'),
    ('os', 'getenv'),
}

# Known SQL sinks
SQL_SINKS = {'execute', 'executemany', 'raw', 'query'}

class SQLiVisitor(ast.NodeVisitor):
    """AST visitor: taint tracking + sink detection."""
    def __init__(self, filename: str):
        self.filename = filename
        self.tainted: Set[str] = set() # var names that are tainted
        self.findings: List[Dict] = []
        self.scope_stack = [{}] # for basic scope tracking

    def current_scope(self) -> Dict[str, bool]:
        return self.scope_stack[-1]

    def mark_tainted(self, name: str):
        self.current_scope()[name] = True
        self.tainted.add(name)

    def is_tainted(self, name: str) -> bool:
        return any(name in scope and scope[name] for scope in self.scope_stack)

    def visit_Assign(self, node: ast.Assign):
        """x = request.args.get('id') -> mark x tainted"""
        if isinstance(node.value, ast.Call) and self._is_source(node.value):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    self.mark_tainted(target.id)
        # x = f"select {user}" -> if user tainted, x tainted
        elif self._expr_is_tainted(node.value):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    self.mark_tainted(target.id)
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call):
        """cursor.execute(query) -> check if query tainted"""
        if isinstance(node.func, ast.Attribute) and node.func.attr in SQL_SINKS:
            if node.args:
                arg = node.args[0]
                if self._expr_is_tainted(arg):
                    self.findings.append({
                        'file': self.filename,
                        'line': node.lineno,
                        'col': node.col_offset,
                        'type': 'SQL Injection',
                        'detail': f'Tainted data flows to {node.func.attr}()',
                        'sink': ast.unparse(node.func) if hasattr(ast, 'unparse') else node.func.attr
                    })
        self.generic_visit(node)

    def _is_source(self, node: ast.Call) -> bool:
        """Check if call is request.args.get(), input(), etc"""
        if isinstance(node.func, ast.Attribute):
            parts = []
            cur = node.func
            while isinstance(cur, ast.Attribute):
                parts.append(cur.attr)
                cur = cur.value
            if isinstance(cur, ast.Name):
                parts.append(cur.id)
            parts = tuple(reversed(parts))
            return any(parts[:len(src)] == src for src in TAINT_SOURCES)
        if isinstance(node.func, ast.Name) and (node.func.id,) in TAINT_SOURCES:
            return True
        return False

    def _expr_is_tainted(self, node: ast.expr) -> bool:
        """Recursively check if expr contains tainted var or string concat"""
        if isinstance(node, ast.Name):
            return self.is_tainted(node.id)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add): # str + str
            return self._expr_is_tainted(node.left) or self._expr_is_tainted(node.right)
        if isinstance(node, ast.JoinedStr): # f-string
            return any(self._expr_is_tainted(v) for v in node.values if isinstance(v, ast.FormattedValue))
        if isinstance(node, ast.Call) and self._is_source(node):
            return True
        if isinstance(node, ast.Subscript): # request.args['id']
            return self._expr_is_tainted(node.value)
        return False

def scan_file(path: str) -> List[Dict]:
    """Parse file and run visitor."""
    try:
        with open(path, 'r', encoding='utf-8') as f:
            tree = ast.parse(f.read(), filename=path)
    except Exception as e:
        return [{'file': path, 'line': 0, 'type': 'Parse Error', 'detail': str(e)}]
    visitor = SQLiVisitor(path)
    visitor.visit(tree)
    return visitor.findings

def scan_dir(root: str) -> List[Dict]:
    findings = []
    for dirpath, _, files in os.walk(root):
        for fn in files:
            if fn.endswith('.py'):
                findings.extend(scan_file(os.path.join(dirpath, fn)))
    return findings

def main():
    if len(sys.argv) < 2:
        print("Usage: python 197_sast_scanner.py file.py | --dir./src")
        sys.exit(1)

    if sys.argv[1] == '--dir':
        results = scan_dir(sys.argv[2])
    else:
        results = scan_file(sys.argv[1])

    if not results:
        print("No SQLi found.")
        return

    print(f"Found {len(results)} issue(s):")
    for f in results:
        print(f"{f['file']}:{f['line']}:{f.get('col',0)} [{f['type']}] {f['detail']}")

if __name__ == "__main__":
    main()