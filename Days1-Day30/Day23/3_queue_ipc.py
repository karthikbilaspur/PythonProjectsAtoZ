import sys
import time
import multiprocessing as mp

def producer(q, n_items):
    for i in range(n_items):
        q.put(i * i)
        print(f"Produced: {i * i}")
    q.put(None) # sentinel

def consumer(q):
    while True:
        item = q.get()
        if item is None:
            break
        print(f"Consumed: {item}")
        time.sleep(0.1)

if __name__ == "__main__":
    n_items = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    q = mp.Queue()

    p = mp.Process(target=producer, args=(q, n_items))
    c = mp.Process(target=consumer, args=(q,))

    c.start()
    p.start()

    p.join()
    c.join()
    print("Queue drained")