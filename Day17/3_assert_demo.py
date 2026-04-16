#!/usr/bin/env python3
"""Demo common unittest assertions"""
import unittest

class TestAssertions(unittest.TestCase):
    def test_assertions(self):
        self.assertTrue(True)
        self.assertFalse(False)
        self.assertEqual(1, 1)
        self.assertNotEqual(1, 2)
        self.assertIn(3, [1, 2, 3])
        self.assertGreater(5, 2)
        self.assertRaises(ValueError, int, "abc")
        print("All assertions passed")

if __name__ == "__main__":
    unittest.main()