import sys
import timeit

def sum_loop(n):
    total = 0
    for i in range(n):
        total += i
    return total

def sum_builtin(n):
    return sum(range(n))

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 100000

    t1 = timeit.timeit(lambda: sum_loop(n), number=100)
    t2 = timeit.timeit(lambda: sum_builtin(n), number=100)

    print(f"n={n}, 100 runs each")
    print(f"for-loop: {t1:.4f}s")
    print(f"builtin sum: {t2:.4f}s")
    print(f"Speedup: {t1/t2:.1f}x")