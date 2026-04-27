"""
171_ast_code_linter.py
Parse Python code and flag issues using ast module
Run: python 171_ast_code_linter.py file.py
Run on dir: python 171_ast_code_linter.py./src/

pip install astunparse # optional, for better error messages
"""
import ast
import sys
from pathlib import Path
from typing import List, Tuple
from collections import defaultdict

# ==================== LINTER RULES ====================
class Linter(ast.NodeVisitor):
    def __init__(self, filename: str, source: str):
        self.filename = filename
        self.source_lines = source.splitlines()
        self.issues: List[Tuple[int, int, str, str]] = [] # line, col, code, msg
        self.imports = {} # name -> line
        self.used_names = set()
        self.func_lengths = {} # func_name -> (start_line, end_line)
        self._current_func_start = None
        self._current_func_name = None

    def add_issue(self, node: ast.AST, code: str, msg: str):
        lineno = getattr(node, 'lineno', 0)
        col = getattr(node, 'col_offset', 0)
        self.issues.append((lineno, col, code, msg))

    # Rule E001: bare except
    def visit_ExceptHandler(self, node: ast.ExceptHandler):
        if node.type is None:
            self.add_issue(node, "E001", "Bare except: catch specific exceptions")
        self.generic_visit(node)

    # Rule E002: mutable default args
    def visit_FunctionDef(self, node: ast.FunctionDef):
        self._current_func_start = node.lineno
        self._current_func_name = node.name

        for default in node.args.defaults:
            if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                self.add_issue(
                    default, "E002",
                    f"Mutable default arg in {node.name}: use None and init inside"
                )

        # Track for E006 long function
        self.generic_visit(node)
        if self._current_func_start:
            end = getattr(node, 'end_lineno', node.lineno)
            self.func_lengths[node.name] = (self._current_func_start, end)
        self._current_func_start = None

    # Rule W001: print statements
    def visit_Call(self, node: ast.Call):
        if isinstance(node.func, ast.Name) and node.func.id == "print":
            self.add_issue(node, "W001", "print() found: use logging instead")
        self.generic_visit(node)

    # Rule E003: eval/exec
    def visit_Call(self, node: ast.Call):
        if isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
            self.add_issue(node, "E003", f"{node.func.id}() is dangerous")
        # still check print
        if isinstance(node.func, ast.Name) and node.func.id == "print":
            self.add_issue(node, "W001", "print() found: use logging instead")
        self.generic_visit(node)

    # Track imports for W002
    def visit_Import(self, node: ast.Import):
        for alias in node.names:
            name = alias.asname or alias.name.split('.')[0]
            self.imports[name] = node.lineno
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom):
        for alias in node.names:
            if alias.name == "*":
                self.add_issue(node, "E004", "import * is not allowed")
            else:
                name = alias.asname or alias.name
                self.imports[name] = node.lineno
        self.generic_visit(node)

    # Track name usage for unused import check
    def visit_Name(self, node: ast.Name):
        if isinstance(node.ctx, ast.Load):
            self.used_names.add(node.id)
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute):
        # For `os.path`, mark `os` as used
        if isinstance(node.value, ast.Name):
            self.used_names.add(node.value.id)
        self.generic_visit(node)

    # Rule E005: == None or!= None
    def visit_Compare(self, node: ast.Compare):
        for i, op in enumerate(node.ops):
            if isinstance(op, (ast.Eq, ast.NotEq)):
                comp = node.comparators[i]
                if isinstance(comp, ast.Constant) and comp.value is None:
                    op_str = "==" if isinstance(op, ast.Eq) else "!="
                    self.add_issue(
                        node, "E005",
                        f"Use 'is None' not '{op_str} None'"
                    )
        self.generic_visit(node)

    def finalize(self):
        # Rule W002: unused imports
        for name, lineno in self.imports.items():
            if name not in self.used_names and name!= "_": # _ is intentional unused
                # fake node for lineno
                class Fake: lineno = lineno; col_offset = 0
                self.add_issue(Fake(), "W002", f"Unused import: {name}")

        # Rule E006: function too long
        for fname, (start, end) in self.func_lengths.items():
            length = end - start + 1
            if length > 50:
                class Fake: lineno = start; col_offset = 0
                self.add_issue(Fake(), "E006", f"Function {fname} too long: {length} lines > 50")

# ==================== RUNNER ====================
def lint_file(path: Path) -> List[Tuple[int, int, str, str, str]]:
    try:
        src = path.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=str(path))
    except SyntaxError as e:
        return [(e.lineno or 0, e.offset or 0, "E999", f"SyntaxError: {e.msg}", str(path))]
    except Exception as e:
        return [(0, 0, "E999", f"Failed to parse: {e}", str(path))]

    linter = Linter(str(path), src)
    linter.visit(tree)
    linter.finalize()

    return [(l, c, code, msg, str(path)) for l, c, code, msg in linter.issues]

def lint_path(path: Path):
    all_issues = []
    files = [path] if path.is_file() else path.rglob("*.py")

    for f in files:
        if any(p.startswith('.') for p in f.parts): # skip.venv
            continue
        issues = lint_file(f)
        all_issues.extend(issues)

    # Sort by file, line, col
    all_issues.sort(key=lambda x: (x[4], x[0], x[1]))

    # Group by file for pretty print
    by_file = defaultdict(list)
    for l, c, code, msg, fname in all_issues:
        by_file[fname].append((l, c, code, msg))

    total = 0
    for fname, issues in by_file.items():
        print(f"\n{fname}")
        for l, c, code, msg in issues:
            print(f" {l:4d}:{c:<2d} {code} {msg}")
            total += 1

    print(f"\nFound {total} issues in {len(by_file)} files")
    return total

# ==================== TEST CODE ====================
DEMO_CODE = '''
import os, sys
import json
from math import *

def bad_func(data=[]): # E002
    try:
        eval("1+1") # E003
        print(data) # W001
    except: # E001
        pass
    if data == None: # E005
        return

def long_func():
    # pretend 60 lines
    x = 1
    x = 1
    x = 1
    #... imagine 50 more
'''

def main():
    if len(sys.argv) < 2:
        print("Usage: python 171_ast_code_linter.py <file_or_dir>")
        print("Demo: python 171_ast_code_linter.py demo")
        sys.exit(1)

    target = sys.argv[1]
    if target == "demo":
        tmp = Path("_demo_lint.py")
        tmp.write_text(DEMO_CODE)
        lint_path(tmp)
        tmp.unlink()
    else:
        path = Path(target)
        if not path.exists():
            print(f"Path not found: {path}")
            sys.exit(1)
        exit_code = 1 if lint_path(path) > 0 else 0
        sys.exit(exit_code) # non-zero if issues found, for CI

if __name__ == "__main__":
    main()