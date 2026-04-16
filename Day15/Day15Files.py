#!/usr/bin/env python3
"""
Day 15: Data Structures & Parallelism
10 stdlib programs in one CLI.
Usage: python Day15Files.py --help
Modules: collections, itertools, functools, concurrent.futures, contextlib
"""
import argparse
import time
import urllib.request
from collections import Counter, deque
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from contextlib import contextmanager
from functools import lru_cache, partial
from itertools import chain, groupby, permutations
from pathlib import Path

def cmd_counter(args):
    text = args.file.read_text(encoding='utf-8').lower()
    words = ''.join(c if c.isalnum() else ' ' for c in text).split()
    for w, n in Counter(words).most_common(args.n):
        print(f"{w}: {n}")

def cmd_groupby(args):
    lines = sorted(args.file.read_text(encoding='utf-8').splitlines())
    for date, group in groupby(lines, key=lambda x: x[:10]):
        print(f"{date}: {len(list(group))}")

def cmd_chain(args):
    all_lines = chain.from_iterable(f.read_text(encoding='utf-8').splitlines() for f in args.files)
    for i, line in enumerate(all_lines, 1): print(f"{i}: {line}")

@lru_cache(maxsize=None)
def fib(n): return n if n < 2 else fib(n-1) + fib(n-2)
def cmd_cache(args):
    start = time.perf_counter()
    print(f"fib({args.n}) = {fib(args.n)} in {time.perf_counter()-start:.4f}s")

def cmd_threads(args):
    def fetch(u):
        try: return len(urllib.request.urlopen(u, timeout=5).read())
        except: return 0
    urls = args.file.read_text().splitlines()
    with ThreadPoolExecutor(max_workers=5) as ex:
        for u, r in zip(urls, ex.map(fetch, urls)): print(f"{u}: {r}")

def cmd_deque(args):
    d = deque(args.file.read_text(encoding='utf-8').splitlines(), maxlen=args.n)
    for line in d: print(line)

def cmd_perm(args):
    for p in permutations(args.text): print(''.join(p))

def cmd_partial(_):
    conn = partial(print, "DB:")
    conn("connected to prod")

@contextmanager
def timer(name="Block"):
    start = time.perf_counter(); yield
    print(f"{name}: {time.perf_counter()-start:.3f}s")
def cmd_timer(_):
    with timer("demo"): sum(range(1_000_000))

def is_prime(n):
    if n < 2: return False
    for i in range(2, int(n**0.5)+1):
        if n % i == 0: return False
    return True
def cmd_process(args):
    with ProcessPoolExecutor() as ex:
        print(f"Primes: {sum(ex.map(is_prime, range(args.limit)))}")

def main():
    p = argparse.ArgumentParser(description="Day 15: Data Structures & Parallelism")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("counter"); s.add_argument("file", type=Path); s.add_argument("n", type=int); s.set_defaults(func=cmd_counter)
    s = sub.add_parser("groupby"); s.add_argument("file", type=Path); s.set_defaults(func=cmd_groupby)
    s = sub.add_parser("chain"); s.add_argument("files", type=Path, nargs='+'); s.set_defaults(func=cmd_chain)
    s = sub.add_parser("cache"); s.add_argument("n", type=int); s.set_defaults(func=cmd_cache)
    s = sub.add_parser("threads"); s.add_argument("file", type=Path); s.set_defaults(func=cmd_threads)
    s = sub.add_parser("deque"); s.add_argument("file", type=Path); s.add_argument("n", type=int); s.set_defaults(func=cmd_deque)
    s = sub.add_parser("perm"); s.add_argument("text"); s.set_defaults(func=cmd_perm)
    s = sub.add_parser("partial"); s.set_defaults(func=cmd_partial)
    s = sub.add_parser("timer"); s.set_defaults(func=cmd_timer)
    s = sub.add_parser("process"); s.add_argument("limit", type=int); s.set_defaults(func=cmd_process)

    args = p.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()