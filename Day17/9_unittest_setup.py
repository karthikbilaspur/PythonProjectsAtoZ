#!/usr/bin/env python3
"""unittest with setUp and tearDown"""
import unittest

class TestSetup(unittest.TestCase):
    def setUp(self):
        self.data = [1, 2, 3]
        print("setUp: created data")

    def tearDown(self):
        print("tearDown: cleaned up")

    def test_sum(self):
        self.assertEqual(sum(self.data), 6)

    def test_len(self):
        self.assertEqual(len(self.data), 3)

if __name__ == "__main__":
    unittest.main()