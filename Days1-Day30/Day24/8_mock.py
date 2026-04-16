import unittest
from unittest.mock import patch
import time

def get_timestamp():
    return time.time()

def log_event():
    ts = get_timestamp()
    return f"event at {int(ts)}"

class TestMock(unittest.TestCase):
    @patch("time.time")
    def test_log_event(self, mock_time):
        mock_time.return_value = 1700000000.0
        result = log_event()
        self.assertEqual(result, "event at 1700000000")
        mock_time.assert_called_once()

if __name__ == "__main__":
    unittest.main()