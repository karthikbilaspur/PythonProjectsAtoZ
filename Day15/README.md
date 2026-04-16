# Day 15: Data Structures & Parallelism

Day 15 of "Stdlib Power Tools". Master Python's built-in tools for counting, grouping, caching, and running code in parallel. No pip installs.

## Core Modules

| Module | Use Case |
| --- | --- |
| `collections` | `Counter`, `deque`, `defaultdict` for fast data structures |
| `itertools` | `groupby`, `chain`, `permutations` for lazy iteration |
| `functools` | `lru_cache`, `partial` to speed up and configure functions |
| `concurrent.futures` | `ThreadPoolExecutor`, `ProcessPoolExecutor` for parallelism |
| `contextlib` | Build your own `with` blocks with `@contextmanager` |

## 10 Tools Included

| Command | Description | Example |
| --- | --- | --- |
| `counter` | Top N words in file | `python Day15Files.py counter book.txt 10` |
| `groupby` | Group log lines by date | `python Day15Files.py groupby app.log` |
| `chain` | Cat multiple files | `python Day15Files.py chain a.txt b.txt` |
| `cache` | Demo lru_cache speedup | `python Day15Files.py cache 35` |
| `threads` | Parallel URL fetch | `python Day15Files.py threads urls.txt` |
| `deque` | Show last N lines | `python Day15Files.py deque log.txt 20` |
| `perm` | All permutations | `python Day15Files.py perm abc` |
| `partial` | Demo partial func | `python Day15Files.py partial` |
| `timer` | Context manager timer | `python Day15Files.py timer` |
| `process` | Count primes in parallel | `python Day15Files.py process 100000` |

## Quick Start
```bash
python Day15Files.py --help
python Day15Files.py counter README.md 5
python Day15Files.py cache 40
