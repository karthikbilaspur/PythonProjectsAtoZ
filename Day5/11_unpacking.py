# * unpacks lists/tuples, ** unpacks dicts into function args
def add(a, b, c):
    return a + b + c

nums = [1, 2, 3]
print(add(*nums)) # *nums = 1, 2, 3

config = {"sep": "-", "end": "!\n"}
print("a", "b", "c", **config) # **config = sep='-', end='!\n'