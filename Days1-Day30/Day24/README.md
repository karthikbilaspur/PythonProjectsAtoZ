# Day 24: Testing & Profiling

**Focus**: Prove your code works and measure where time and memory go.

Day 23 gave you parallelism. Day 24 gives you confidence and speed. Test first, optimize second, measure always.

## Core Modules

| Module | Use Case |
| --- | --- |
| `unittest` | Built-in test framework, TestCase, assertions |
| `pytest` | Fixtures, parametrize, simpler asserts |
| `timeit` | Micro-benchmarks for small code snippets |
| `cProfile` | Function-level CPU profiling |
| `pstats` | Analyze profile output |
| `tracemalloc` | Track memory allocations by line |
| `doctest` | Tests embedded in docstrings |
| `unittest.mock` | Patch functions, fake time, isolate units |

## Programs

| File | Concept | Example |
| --- | --- | --- |
| 01_unittest_basic.py | TestCase, assertEqual | `python 01_unittest_basic.py` |
| 02_pytest_funcs.py | pytest functions + parametrize | `pytest 02_pytest_funcs.py -v` |
| 03_fixtures.py | pytest fixtures + teardown | `pytest 03_fixtures.py -v` |
| 04_timeit_basic.py | timeit for microbench | `python 04_timeit_basic.py` |
| 05_cprofile.py | cProfile + pstats top 10 | `python 05_cprofile.py` |
| 06_tracemalloc.py | Track memory by line | `python 06_tracemalloc.py 100000` |
| 07_doctest.py | doctest examples | `python -m doctest -v 07_doctest.py` |
| 08_mock.py | unittest.mock.patch | `python 08_mock.py` |
| 09_bench_compare.py | timeit compare 2 approaches | `python 09_bench_compare.py 50000` |
| 10_profile_decorator.py | @profile decorator wrapper | `python 10_profile_decorator.py` |