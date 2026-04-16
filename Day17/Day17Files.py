#!/usr/bin/env python3
"""Day 17 Runner: demos all testing/logging tools"""
import subprocess, sys

files = [
    "01_test_basic.py",
    "02_doctest.py",
    "03_assert_demo.py",
    "04_log_levels.py",
    "05_log_file.py",
    "06_log_format.py",
    "07_traceback.py",
    "09_unittest_setup.py",
    "10_mock_basic.py",
    "11_log_rotate.py",
    "12_skip_test.py",
    "13_subtest.py",
    "14_capture_log.py",
    "15_coverage_count.py"
]

def main():
    print("Day 17: Testing, Logging & Debugging\n")
    for f in files:
        print(f"\n=== Running: {f} ===")
        subprocess.run([sys.executable, f])
    print("\nNote: 08_pdb_demo.py skipped - it drops into interactive debugger")

if __name__ == "__main__":
    main()