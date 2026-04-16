import cProfile
import pstats
import io
import functools

def profile(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        pr = cProfile.Profile()
        pr.enable()
        result = func(*args, **kwargs)
        pr.disable()
        s = io.StringIO()
        ps = pstats.Stats(pr, stream=s).sort_stats("cumtime")
        ps.print_stats(5)
        print(f"Profile for {func.__name__}:")
        print(s.getvalue())
        return result
    return wrapper

@profile
def work():
    return sum(i * i for i in range(100000))

if __name__ == "__main__":
    print(work())