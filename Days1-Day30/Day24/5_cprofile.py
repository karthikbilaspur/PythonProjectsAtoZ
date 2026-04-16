import cProfile
import pstats
import io

def slow_func():
    total = 0
    for i in range(200000):
        total += i * i
    return total

def caller():
    for _ in range(5):
        slow_func()

if __name__ == "__main__":
    pr = cProfile.Profile()
    pr.enable()
    caller()
    pr.disable()

    s = io.StringIO()
    ps = pstats.Stats(pr, stream=s).sort_stats("cumtime")
    ps.print_stats(10)
    print(s.getvalue())