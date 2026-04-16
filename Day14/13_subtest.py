#!/usr/bin/env python3
"""unittest subTest for looped tests"""
import unittest

def is_even(n):
    return n % 2 == 0

class TestSubTest(unittest.TestCase):
    def test_even_numbers(self):
        for n in [2, 4, 6, 7, 8]:
            with self.subTest(n=n):
                self.assertTrue(is_even(n), f"{n} should be even")

if __name__ == "__main__":
    unittest.main()