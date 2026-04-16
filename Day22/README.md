# Day 22: Asyncio & Coroutines

**Focus**: Concurrent I/O with `async/await`. Zero threads unless you call `to_thread`.

## Core Modules

| Module | Use Case |

| --- | --- |
| `asyncio` | Event loop, tasks, gather, queues, locks |
| `asyncio.subprocess` | Non-blocking shell |
| `concurrent.futures` | Bridge to threads/processes |

## Programs

| File | Concept | Example |

| --- | --- | --- |
| 01_fetch.py | gather | `python 01_fetch.py https://example.com https://httpbin.org` |
| 02_sleep.py | asyncio.sleep | `python 02_sleep.py --delay 0.5` |
| 03_task.py | create_task/cancel | `python 03_task.py --cancel 0.5` |
| 04_queue.py | Queue | `python 04_queue.py 5` |
| 05_timeout.py | wait_for | `python 05_timeout.py --delay 2 --timeout 1` |
| 06_shell.py | subprocess_shell | `python 06_shell.py "echo hi"` |
| 07_server.py | start_server | `python 07_server.py --port 8888` |
| 08_gather_vs_loop.py | benchmark | `python 08_gather_vs_loop.py 10` |
| 09_sem.py | Semaphore | `python 09_sem.py 10 --limit 3` |
| 10_to_thread.py | to_thread | `python 10_to_thread.py file1.txt file2.txt` |
| 11_as_completed.py | as_completed | `python 11_as_completed.py 5` |
| 12_shield.py | shield | `python 12_shield.py --cancel 0.5` |
| 13_event.py | Event | `python 13_event.py --delay 1` |
| 14_lock.py | Lock | `python 14_lock.py 5` |
| 15_tcp_client.py | open_connection | `python 15_tcp_client.py hello` |
