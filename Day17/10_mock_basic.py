#!/usr/bin/env python3
"""unittest.mock basics"""
import unittest
from unittest.mock import Mock
import urllib.request

def get_status(url):
    with urllib.request.urlopen(url) as r:
        return r.status

class TestMock(unittest.TestCase):
    def test_mock_urlopen(self):
        mock_response = Mock()
        mock_response.status = 200
        mock_response.__enter__.return_value = mock_response

        with unittest.mock.patch('urllib.request.urlopen', return_value=mock_response):
            result = get_status("http://fake.com")
            self.assertEqual(result, 200)
        print("Mock test passed")

if __name__ == "__main__":
    unittest.main()