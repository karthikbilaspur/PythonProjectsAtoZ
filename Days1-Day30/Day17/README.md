# Day 17: Testing, Logging & Debugging

**Focus**: Write code that tests itself and tells you what went wrong.

## Core Modules
| Module | Use Case |
| --- | --- |
| `unittest` | Test cases, assertions, test discovery |
| `doctest` | Tests inside docstrings |
| `logging` | Levels, formatters, file vs console |
| `pdb` | Built-in debugger, breakpoints |
| `traceback` | Pretty-print stack traces |

## Programs
| File | Concept | What It Does |
| --- | --- | --- |
| 01_test_basic.py | unittest.TestCase | Basic test class with assertions |
| 02_doctest.py | doctest | Tests inside docstrings |
| 03_assert_demo.py | assert methods | assertEqual, assertIn, assertRaises |
| 04_log_levels.py | logging levels | DEBUG, INFO, WARNING, ERROR, CRITICAL |
| 05_log_file.py | FileHandler | Log to app.log instead of console |
| 06_log_format.py | Formatter | Custom format with file:line |
| 07_traceback.py | traceback.print_exc | Print full stack trace |
| 08_pdb_demo.py | pdb.set_trace | Drop into debugger |
| 09_unittest_setup.py | setUp/tearDown | Test fixtures |
| 10_mock_basic.py | unittest.mock | Mock external calls |
| 11_log_rotate.py | RotatingFileHandler | Auto-rotate logs by size |
| 12_skip_test.py | @unittest.skip | Conditionally skip tests |
| 13_subtest.py | subTest | Loop tests without stopping |
| 14_capture_log.py | assertLogs | Test that code logs correctly |
| 15_coverage_count.py | inspect | Count test vs code functions |

## Run All Demos
```bash
python Day17Files.py