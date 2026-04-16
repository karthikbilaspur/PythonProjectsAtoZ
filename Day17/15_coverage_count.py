#!/usr/bin/env python3
"""Count tested vs untested functions"""
import inspect

def func_a(): pass
def func_b(): pass
def test_func_a(): pass

def main():
    all_funcs = [name for name, obj in globals().items()
                 if inspect.isfunction(obj) and not name.startswith('_')]
    tests = [f for f in all_funcs if f.startswith('test_')]
    code = [f for f in all_funcs if not f.startswith('test_')]

    print(f"Code functions: {len(code)} - {code}")
    print(f"Test functions: {len(tests)} - {tests}")
    print(f"Coverage: {len(tests)}/{len(code)} functions have tests")

if __name__ == "__main__":
    main()