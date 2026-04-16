#!/usr/bin/env python3
"""
Day 13: Date, Time & System Info
10 stdlib programs in one CLI.
Usage: python Day13Files.py --help
Modules: datetime, time, calendar, platform, sys, os
"""
import argparse
import calendar
import os
import platform
import sys
import time
from datetime import date, datetime, timedelta, timezone

def cmd_days_until(args):
    delta = args.target - date.today()
    print(f"{delta.days} days {'until' if delta.days >= 0 else 'since'} {args.target}")

def cmd_uptime(_):
    start = time.perf_counter()
    input("Press Enter to stop...")
    print(f"Elapsed: {time.perf_counter() - start:.3f}s")

def cmd_calendar(_):
    today = date.today()
    cal = calendar.TextCalendar(calendar.SUNDAY)
    print(cal.formatmonth(today.year, today.month))

def cmd_tz_convert(args):
    dt = args.dt.replace(tzinfo=timezone(timedelta(hours=5, minutes=30)))
    utc = dt.astimezone(timezone.utc)
    print(f"{dt.isoformat()} -> {utc.isoformat()}")

def cmd_sysinfo(_):
    print(f"System: {platform.system()} {platform.release()}")
    print(f"Machine: {platform.machine()}")
    print(f"Python: {sys.version.split()[0]}")
    print(f"CPU count: {os.cpu_count()}")
    print(f"Platform: {sys.platform}")

def cmd_age(args):
    dob, today = args.dob, date.today()
    years = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    print(f"Age: {years} years")

def cmd_deadline(args):
    diff = (args.date - date.today()).days
    if diff < 0:
        print(f"Overdue by {-diff} days")
    elif diff <= 7:
        print(f"Warning: deadline in {diff} days")
    else:
        print(f"Deadline in {diff} days")

def cmd_timer(args):
    for i in range(args.seconds, 0, -1):
        print(f"{i}...", end="\r", flush=True)
        time.sleep(1)
    print("Done! ")

def cmd_weekday(args):
    print(f"{args.date} was a {args.date.strftime('%A')}")

def cmd_timestamp(_):
    now = datetime.now().astimezone()
    print(f"ISO: {now.isoformat(timespec='seconds')}")
    print(f"Filename: {now.strftime('%Y%m%d_%H%M%S')}")

def main():
    p = argparse.ArgumentParser(description="Day 13: Time & System Power Tools")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("days-until"); s.add_argument("target", type=date.fromisoformat); s.set_defaults(func=cmd_days_until)
    s = sub.add_parser("uptime"); s.set_defaults(func=cmd_uptime)
    s = sub.add_parser("calendar"); s.set_defaults(func=cmd_calendar)
    s = sub.add_parser("tz-convert"); s.add_argument("dt", type=datetime.fromisoformat); s.set_defaults(func=cmd_tz_convert)
    s = sub.add_parser("sysinfo"); s.set_defaults(func=cmd_sysinfo)
    s = sub.add_parser("age"); s.add_argument("dob", type=date.fromisoformat); s.set_defaults(func=cmd_age)
    s = sub.add_parser("deadline"); s.add_argument("date", type=date.fromisoformat); s.set_defaults(func=cmd_deadline)
    s = sub.add_parser("timer"); s.add_argument("seconds", type=int); s.set_defaults(func=cmd_timer)
    s = sub.add_parser("weekday"); s.add_argument("date", type=date.fromisoformat); s.set_defaults(func=cmd_weekday)
    s = sub.add_parser("timestamp"); s.set_defaults(func=cmd_timestamp)

    args = p.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()