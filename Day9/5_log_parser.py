"""
Day 9 Program 5: filter + map + lambda for Log Processing
Explanation: Real logs are messy. filter keeps only ERROR lines. map extracts timestamp
and message using split. lambda does parsing inline. Then another filter for last 24h.
Shows functional approach to ETL: Extract lines, Transform with map, Load results.
"""
from datetime import datetime, timedelta

logs = [
    "2026-04-09 10:15:22 INFO User login",
    "2026-04-09 11:02:11 ERROR DB timeout",
    "2026-04-08 22:45:00 ERROR Auth failed",
    "2026-04-09 12:30:45 INFO Page loaded",
    "2026-04-09 13:01:03 ERROR 500 server",
    "2026-04-07 09:10:00 WARN High memory"
]

def parse_errors(log_lines):
    # filter 1: keep ERROR only
    errors = filter(lambda line: "ERROR" in line, log_lines)
    # map: parse into dict with timestamp + msg
    parsed = map(
        lambda line: {
            "time": line[:19],
            "msg": line[26:]
        },
        errors
    )
    # filter 2: last 24 hours
    cutoff = datetime.now() - timedelta(days=1)
    recent = filter(
        lambda e: datetime.strptime(e["time"], "%Y-%m-%d %H:%M:%S") >= cutoff,
        parsed
    )
    return list(recent)

if __name__ == "__main__":
    recent_errors = parse_errors(logs)
    for e in recent_errors:
        print(f"[{e['time']}] {e['msg']}")