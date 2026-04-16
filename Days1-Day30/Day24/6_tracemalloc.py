import sys
import tracemalloc

def make_lists(n):
    a = [i for i in range(n)]
    b = [i * i for i in range(n)]
    return a, b

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 100000
    tracemalloc.start()

    a, b = make_lists(n)

    snapshot = tracemalloc.take_snapshot()
    top = snapshot.statistics("lineno")

    print(f"Top 5 memory blocks for n={n}")
    for stat in top[:5]:
        print(stat)