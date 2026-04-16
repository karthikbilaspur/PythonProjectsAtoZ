"""
Day 10 Program 7: sys.argv for CLI Tools + __name__ guard
Explanation: sys.argv is list of command line args. sys.argv[0] is script name.
We parse operation + numbers. Wrap in try/except for bad input. __name__ guard means
you can 'import calculator' to use add() in other files, but running this file
directly gives you a CLI. This is how most Python tools work.
"""
import sys

def add(a, b): return a + b
def sub(a, b): return a - b
def mul(a, b): return a * b
def div(a, b):
    if b == 0: raise ValueError("Cannot divide by zero")
    return a / b

OPS = {"add": add, "sub": sub, "mul": mul, "div": div}

def calculate(op, x, y):
    if op not in OPS:
        raise ValueError(f"Unknown operation: {op}. Use {list(OPS.keys())}")
    return OPS[op](x, y)

def print_usage():
    print("Usage: python calculator.py <add|sub|mul|div> <num1> <num2>")
    print("Example: python calculator.py add 5 3")

if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args)!= 3:
        print_usage()
        sys.exit(1)

    op, a_str, b_str = args
    try:
        a, b = float(a_str), float(b_str)
        result = calculate(op, a, b)
        print(f"{a} {op} {b} = {result}")
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)