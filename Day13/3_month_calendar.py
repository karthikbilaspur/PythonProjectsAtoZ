#  What it does: Print current month’s calendar to terminal.

#!/usr/bin/env python3
import calendar
from datetime import date

def main():
    today = date.today()
    cal = calendar.TextCalendar(calendar.SUNDAY)
    print(cal.formatmonth(today.year, today.month))

if __name__ == "__main__":
    main()