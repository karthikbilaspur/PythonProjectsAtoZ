import sys
import multiprocessing as mp

def increment(shared_val, shared_arr, idx):
    with shared_val.get_lock():
        shared_val.value += 1
    shared_arr[idx] = idx * idx

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    counter = mp.Value('i', 0)
    squares = mp.Array('i', n)

    procs = [mp.Process(target=increment, args=(counter, squares, i)) for i in range(n)]
    for p in procs:
        p.start()
    for p in procs:
        p.join()

    print(f"Counter: {counter.value}")
    print(f"Squares: {list(squares)}")aD