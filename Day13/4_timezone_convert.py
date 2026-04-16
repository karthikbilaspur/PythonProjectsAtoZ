#  What it does: Convert naive time + IST to UTC using datetime.

#!/usr/bin/env python3
import sys
from datetime import datetime, timedelta, timezone

def main():
    if len(sys.argv)!= 3:
        print("Usage: python 04_timezone_convert.py '2026-04-09 15:00' IST")
        sys.exit(1)

    dt_str, tz = sys.argv[1], sys.argv[2]
    dt = datetime.fromisoformat(dt_str)

    if tz.upper() == "IST":
        offset = timezone(timedelta(hours=5, minutes=30))
        dt = dt.replace(tzinfo=offset)
    else:
        print("Only IST supported in stdlib example")
        sys.exit(1)

    utc = dt.astimezone(timezone.utc)
    print(f"{dt.isoformat()} -> {utc.isoformat()}")

if __name__ == "__main__":
    main()