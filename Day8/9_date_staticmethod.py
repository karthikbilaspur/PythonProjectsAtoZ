"""
Day 8 Program 9: @staticmethod for Validation Helpers
Explanation: is_valid checks date format but needs no Date object. It's a utility related
to dates, so we keep it in Date class for organization. @staticmethod because it doesn't
use self or cls. Just a pure function namespaced inside Date.
"""
class Date:
    def __init__(self, year, month, day):
        self.year = year
        self.month = month
        self.day = day

    @staticmethod
    def is_valid(date_str):
        # Check YYYY-MM-DD format without needing a Date instance
        parts = date_str.split("-")
        if len(parts) != 3:
            return False
        try:
            y, m, d = map(int, parts)
            return 1 <= m <= 12 and 1 <= d <= 31
        except ValueError:
            return False

    def __str__(self):
        return f"{self.year}-{self.month:02d}-{self.day:02d}"

if __name__ == "__main__":
    print(Date.is_valid("2026-04-09")) # True
    print(Date.is_valid("2026-13-01")) # False
    d = Date(2026, 4, 9)
    print(d) # Uses __str__