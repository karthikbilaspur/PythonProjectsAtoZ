"""
Day 10 Program 10: Higher-Order + Closure for Memoization
Explanation: memoize takes a function and returns wrapped version that caches results.
Inner wrapper is closure: it remembers cache. map computes fib for range. Without memoize,
fib(35) repeats work. With it, each n computed once. Functional + performance.
"""
def memoize(func):
    cache = {} # Closure: wrapper remembers this dict
    def wrapper(n):
        if n not in cache:
            cache[n] = func(n) # Compute once, store
        return cache[n]
    return wrapper

def fib(n):
    # Naive recursive fib, slow without memo
    return n if n < 2 else fib(n-1) + fib(n-2)

# Decorate with memoize
fib_fast = memoize(fib)

if __name__ == "__main__":
    nums = range(30, 36) # 30 to 35
    # map applies fib_fast to each num. Memo makes it instant.
    results = list(map(fib_fast, nums))
    for n, res in zip(nums, results):
        print(f"fib({n}) = {res}")