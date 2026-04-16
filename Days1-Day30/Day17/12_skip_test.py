#!/usr/bin/env python3
"""Skip tests conditionally"""
import unittest, sys

class TestSkip(unittest.TestCase):
    @unittest.skip("Skipping this test")
    def test_skipped(self):
        self.fail("Should not run")

    @unittest.skipIf(sys.version_info < (3, 9), "Needs 3.9+")
    def test_version(self):
        self.assertTrue(True)

if __name__ == "__main__":
    unittest.main()