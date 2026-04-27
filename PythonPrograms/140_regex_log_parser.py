import re
import sys
from pathlib import Path
from typing import Iterator, Dict, Any, List
from collections import Counter, defaultdict
import argparse
from datetime import datetime

class LogParser:
    """
    Advanced log parser using compiled regex for performance.
    Streams files line by line to handle multi-GB logs.
    Extracts IPs, errors, timestamps, status codes, and URLs.
    """

    def __init__(self):
        # Pre-compile patterns for speed. Order matters for performance.
        self.patterns = {
            'ipv4': re.compile(r'\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b'),
            'ipv6': re.compile(r'\b(?:[A-F0-9]{1,4}:){7}[A-F0-9]{1,4}\b', re.I),
            'timestamp_common': re.compile(
                r'\[(\d{2}/\w{3}/\d{4}:\d{2}:\d{2}:\d{2} [+-]\d{4})\]|' # Nginx: [10/Oct/2020:13:55:36 +0000]
                r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z?)|' # ISO: 2020-10-10T13:55:36Z
                r'(\w{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})' # Syslog: Oct 10 13:55:36
            ),
            'log_level': re.compile(r'\b(DEBUG|INFO|WARN|WARNING|ERROR|CRITICAL|FATAL)\b', re.I),
            'http_status': re.compile(r'"\s(\d{3})\s'),
            'url': re.compile(r'"(?:GET|POST|PUT|DELETE|PATCH)\s([^"]+)\sHTTP/\d\.\d"'),
            'error_msg': re.compile(
                r'(?:ERROR|WARN|CRITICAL|FATAL|Exception|Traceback|Failed|denied|timeout|refused)[^\\n]*',
                re.I
            ),
        }
        # Stats containers
        self.stats = {
            'total_lines': 0,
            'matched_lines': 0,
            'ip_counter': Counter(),
            'status_counter': Counter(),
            'level_counter': Counter(),
            'errors': []
        }

    def parse_file(self, filepath: Path, follow: bool = False) -> Iterator[Dict[str, Any]]:
        """
        Generator that yields parsed log entries. Uses streaming to handle large files.
        Set follow=True to tail -f behavior.
        """
        with filepath.open('r', errors='ignore') as f:
            if follow:
                f.seek(0, 2) # Go to end of file

            while True:
                line = f.readline()
                if not line:
                    if not follow:
                        break
                    continue

                self.stats['total_lines'] += 1
                parsed = self.parse_line(line)
                if parsed:
                    self.stats['matched_lines'] += 1
                    yield parsed

    def parse_line(self, line: str) -> Dict[str, Any]:
        """Extract all relevant fields from a single log line."""
        result = {'raw': line.strip()}

        # IPs - check both v4 and v6
        ips = self.patterns['ipv4'].findall(line) + self.patterns['ipv6'].findall(line)
        if ips:
            result['ips'] = ips
            self.stats['ip_counter'].update(ips)

        # Timestamp - take first match from any group
        ts_match = self.patterns['timestamp_common'].search(line)
        if ts_match:
            result['timestamp'] = next(g for g in ts_match.groups() if g)

        # Log level
        level_match = self.patterns['log_level'].search(line)
        if level_match:
            level = level_match.group(1).upper()
            result['level'] = level
            self.stats['level_counter'][level] += 1

        # HTTP status
        status_match = self.patterns['http_status'].search(line)
        if status_match:
            status = status_match.group(1)
            result['http_status'] = int(status)
            self.stats['status_counter'][status] += 1

        # URL
        url_match = self.patterns['url'].search(line)
        if url_match:
            result['url'] = url_match.group(1)

        # Error messages - only keep if ERROR/CRITICAL or 5xx status
        if result.get('level') in {'ERROR', 'CRITICAL', 'FATAL'} or \
           (result.get('http_status', 0) >= 500):
            error_match = self.patterns['error_msg'].search(line)
            if error_match:
                result['error'] = error_match.group(0).strip()
                self.stats['errors'].append(result['error'])

        return result if len(result) > 1 else {}

    def summary(self) -> Dict[str, Any]:
        """Return aggregated stats after parsing."""
        return {
            'lines_processed': self.stats['total_lines'],
            'lines_matched': self.stats['matched_lines'],
            'top_ips': self.stats['ip_counter'].most_common(10),
            'status_codes': dict(self.stats['status_counter']),
            'log_levels': dict(self.stats['level_counter']),
            'error_count': len(self.stats['errors']),
            'sample_errors': self.stats['errors'][:5]
        }

def main():
    parser = argparse.ArgumentParser(description="Advanced regex log parser for IPs and errors")
    parser.add_argument('logfile', type=Path, help='Path to log file')
    parser.add_argument('--follow', '-f', action='store_true', help='Tail the file like tail -f')
    parser.add_argument('--errors-only', action='store_true', help='Print only lines with errors')
    parser.add_argument('--stats', action='store_true', help='Print summary stats at end')
    args = parser.parse_args()

    if not args.logfile.exists():
        print(f"Error: File not found: {args.logfile}")
        sys.exit(1)

    log_parser = LogParser()

    try:
        for entry in log_parser.parse_file(args.logfile, follow=args.follow):
            if args.errors_only and 'error' not in entry:
                continue
            print(entry)

    except KeyboardInterrupt:
        print("\nStopped by user")

    if args.stats:
        print("\n--- Summary ---")
        for k, v in log_parser.summary().items():
            print(f"{k}: {v}")

if __name__ == "__main__":
    main()