"""
Day 9 Program 9: functools.partial + map for Configured Functions
Explanation: partial pre-fills some args of a function. make_greeter returns function
with prefix baked in. map applies each greeter to names. Shows functions as first-class:
we create them, store in list, then call. partial = function factory.
"""
from functools import partial

def greet(prefix, name):
    return f"{prefix}, {name}!"

def build_greeters():
    # partial creates new functions with prefix locked in
    hello = partial(greet, "Hello")
    hi = partial(greet, "Hi")
    namaste = partial(greet, "Namaste")
    return [hello, hi, namaste]

def greet_all(names, greeters):
    # For each greeter, map it over all names
    # Returns list of lists: [[hello all names], [hi all names],...]
    return [list(map(g, names)) for g in greeters]

if __name__ == "__main__":
    names = ["Arjun", "Priya", "Kabir"]
    greeters = build_greeters()
    results = greet_all(names, greeters)
    for batch in results:
        print(batch)