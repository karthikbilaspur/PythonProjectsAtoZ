"""
Day 7 Program 7: Higher-Order Functions + reduce to Compose
Explanation: compose(f, g) returns new function h where h(x) = f(g(x)).
We use reduce to chain multiple functions left-to-right. pipeline(5) runs add10,
then double, then square: ((5+10)*2)^2 = 900. Functions are data. We pass them around.
"""
from functools import reduce

def compose2(f, g):
    # Return new function that applies g then f
    return lambda x: f(g(x))

def compose(*funcs):
    # reduce chains all functions: compose(f,g,h) = f(g(h(x)))
    return reduce(compose2, funcs, lambda x: x) # start with identity

# Sample functions
add10 = lambda x: x + 10
double = lambda x: x * 2
square = lambda x: x ** 2
to_str = lambda x: f"Result: {x}"

if __name__ == "__main__":
    # Build pipeline: add10 -> double -> square -> to_str
    pipeline = compose(to_str, square, double, add10)
    print(pipeline(5)) # ((5+10)*2)^2 = 900 -> "Result: 900"

    # Reorder: square -> add10 -> double
    p2 = compose(double, add10, square)
    print(p2(5)) # (5^2+10)*2 = 70