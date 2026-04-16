#!/usr/bin/env python3
"""Test that code logs correctly"""
import unittest, logging

def process(data):
    logging.warning("Processing data")
    return len(data)

class TestLogging(unittest.TestCase):
    def test_logs_warning(self):
        with self.assertLogs(level='WARNING') as cm:
            process([1, 2, 3])
        self.assertIn("Processing data", cm.output[0])
        print("Log captured successfully")

if __name__ == "__main__":
    unittest.main()