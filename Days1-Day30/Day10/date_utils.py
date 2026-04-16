"""
Day 10 Program 8: datetime Module + Package Structure
Explanation: datetime is stdlib for dates. We provide helpers: days_until, is_weekend,
parse_iso, add_business_days. timedelta does date math. strptime parses strings.
This module could live in utils/date_utils.py and be imported as from utils import date_utils.
"""
from datetime import datetime, timedelta

DATE_FMT = "%Y-%m-%d"

def parse_iso(date_str):
    # Parse YYYY-MM-DD to datetime object
    try:
        return datetime.strptime(date_str, DATE_FMT)
    except ValueError:
        raise ValueError(f"Date must be YYYY-MM-DD, got {date_str}")

def days_until(target_date_str):
    # Days from today to target. Negative if past.
    target = parse_iso(target_date_str)
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    delta = target - today
    return delta.days

def is_weekend(date_str):
    # weekday() Monday=0, Sunday=6
    date = parse_iso(date_str)
    return date.weekday() >= 5

def add_business_days(start_date_str, days):
    # Add days, skipping weekends
    date = parse_iso(start_date_str)
    while days > 0:
        date += timedelta(days=1)
        if date.weekday() < 5: # Mon-Fri
            days -= 1
    return date.strftime(DATE_FMT)

def date_range(start_str, end_str):
    # Generator of dates between start and end inclusive
    start, end = parse_iso(start_str), parse_iso(end_str)
    current = start
    while current <= end:
        yield current.strftime(DATE_FMT)
        current += timedelta(days=1)

if __name__ == "__main__":
    print(f"Days until New Year: {days_until('2027-01-01')}")
    print(f"Is 2026-04-11 weekend? {is_weekend('2026-04-11')}") # Saturday
    print(f"10 business days from 2026-04-09: {add_business_days('2026-04-09', 10)}")