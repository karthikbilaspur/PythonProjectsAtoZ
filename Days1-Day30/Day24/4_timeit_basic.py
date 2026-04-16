import timeit

def list_append():
    res = []
    for i in range(10000):
        res.append(i)
    return res

def list_comp():
    return [i for i in range(10000)]

if __name__ == "__main__":
    t1 = timeit.timeit(list_append, number=1000)
    t2 = timeit.timeit(list_comp, number=1000)
    print(f"append loop: {t1:.4f}s")
    print(f"list comp: {t2:.4f}s")
    print(f"Speedup: {t1/t2:.1f}x")