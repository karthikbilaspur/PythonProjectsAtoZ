#!/usr/bin/env python3
import re
import argparse
import json
import csv
from pathlib import Path
from datetime import datetime, timedelta
from collections import Counter, defaultdict

class LogAnalyzer:
    def __init__(self):
        # Common log level patterns
        self.level_patterns = {
            'FATAL': re.compile(r'\b(FATAL|CRITICAL)\b', re.I),
            'ERROR': re.compile(r'\bERROR\b', re.I),
            'WARN': re.compile(r'\b(WARN|WARNING)\b', re.I),
            'INFO': re.compile(r'\bINFO\b', re.I),
            'DEBUG': re.compile(r'\bDEBUG\b', re.I),
            'TRACE': re.compile(r'\bTRACE\b', re.I)
        }
        # Common timestamp formats
        self.time_patterns = [
            re.compile(r'(\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2})'), # 2024-01-15T10:30:45
            re.compile(r'(\d{2}/\w{3}/\d{4}:\d{2}:\d{2}:\d{2})'), # 15/Jan/2024:10:30:45
            re.compile(r'(\w{3} \d{2} \d{2}:\d{2}:\d{2})'), # Jan 15 10:30:45
        ]

    def parse_timestamp(self, line):
        for pattern in self.time_patterns:
            match = pattern.search(line)
            if match:
                ts_str = match.group(1)
                for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S',
                           '%d/%b/%Y:%H:%M:%S', '%b %d %H:%M:%S']:
                    try:
                        if '%Y' not in fmt: # add current year for syslog format
                            ts_str = f"{datetime.now().year} {ts_str}"
                            fmt = f"%Y {fmt}"
                        return datetime.strptime(ts_str, fmt)
                    except ValueError:
                        continue
        return None

    def extract_error_msg(self, line):
        """Try to extract the core error message after level"""
        # Remove timestamp and level, keep message
        msg = re.sub(r'^\S+\s+\S+\s+\S+\s+', '', line) # strip date time pid
        msg = re.sub(r'^\[.*?]\s*', '', msg) # strip [level]
        msg = re.sub(r'^\w+:\s*', '', msg) # strip LEVEL:
        return msg.strip()[:200] # truncate long lines

    def analyze_file(self, filepath, since=None, until=None, patterns=None):
        results = {
            'file': str(filepath),
            'total_lines': 0,
            'levels': Counter(),
            'errors': Counter(),
            'patterns': Counter(),
            'hourly': defaultdict(Counter),
            'first_ts': None,
            'last_ts': None
        }

        try:
            with open(filepath, 'r', errors='ignore') as f:
                for line_num, line in enumerate(f, 1):
                    results['total_lines'] += 1
                    ts = self.parse_timestamp(line)

                    # Time filtering
                    if ts:
                        if not results['first_ts']:
                            results['first_ts'] = ts
                        results['last_ts'] = ts
                        if since and ts < since:
                            continue
                        if until and ts > until:
                            continue
                        hour_key = ts.strftime('%Y-%m-%d %H:00')
                    else:
                        hour_key = 'unknown'

                    # Count log levels
                    found_level = None
                    for level, pattern in self.level_patterns.items():
                        if pattern.search(line):
                            results['levels'][level] += 1
                            results['hourly'][hour_key][level] += 1
                            found_level = level
                            break

                    # Collect error messages for top errors report
                    if found_level in ['ERROR', 'FATAL']:
                        msg = self.extract_error_msg(line)
                        if msg:
                            results['errors'][msg] += 1

                    # Custom pattern search
                    if patterns:
                        for name, pattern in patterns.items():
                            if pattern.search(line):
                                results['patterns'][name] += 1

        except Exception as e:
            print(f"Error reading {filepath}: {e}")

        return results

    def analyze_folder(self, folder, glob='*.log', **kwargs):
        folder_path = Path(folder)
        all_results = []
        for log_file in folder_path.glob(glob):
            if log_file.is_file():
                print(f"Analyzing {log_file.name}...")
                res = self.analyze_file(log_file, **kwargs)
                all_results.append(res)
        return all_results

    def merge_results(self, results_list):
        merged = {
            'files_analyzed': len(results_list),
            'total_lines': sum(r['total_lines'] for r in results_list),
            'levels': Counter(),
            'errors': Counter(),
            'patterns': Counter(),
            'hourly': defaultdict(Counter)
        }
        for r in results_list:
            merged['levels'].update(r['levels'])
            merged['errors'].update(r['errors'])
            merged['patterns'].update(r['patterns'])
            for hour, counts in r['hourly'].items():
                merged['hourly'][hour].update(counts)
        return merged

    def print_report(self, results):
        print("\n" + "="*60)
        print(f"LOG ANALYSIS REPORT")
        print("="*60)
        if 'file' in results:
            print(f"File: {results['file']}")
        else:
            print(f"Files analyzed: {results['files_analyzed']}")
        print(f"Total lines: {results['total_lines']:,}")

        print(f"\n**Log Levels:**")
        for level in ['FATAL', 'ERROR', 'WARN', 'INFO', 'DEBUG', 'TRACE']:
            count = results['levels'].get(level, 0)
            if count:
                print(f"- **{level}**: {count:,}")

        if results['patterns']:
            print(f"\n**Custom Patterns:**")
            for name, count in results['patterns'].most_common():
                print(f"- **{name}**: {count:,}")

        if results['errors']:
            print(f"\n**Top 10 Errors:**")
            for msg, count in results['errors'].most_common(10):
                print(f"- {count:3d}x {msg}")

        if results['hourly']:
            print(f"\n**Peak Error Hours:**")
            error_hours = [(h, c['ERROR'] + c.get('FATAL', 0))
                          for h, c in results['hourly'].items() if 'ERROR' in c or 'FATAL' in c]
            for hour, count in sorted(error_hours, key=lambda x: x[1], reverse=True)[:5]:
                print(f"- {hour}: {count} errors")

    def export_csv(self, results, output_file):
        with open(output_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Metric', 'Value'])
            writer.writerow(['Total Lines', results['total_lines']])
            for level, count in results['levels'].most_common():
                writer.writerow([level, count])
            writer.writerow([])
            writer.writerow(['Top Errors', 'Count'])
            for msg, count in results['errors'].most_common(20):
                writer.writerow([msg, count])
        print(f"CSV report saved to {output_file}")

    def export_json(self, results, output_file):
        # Convert Counter/defaultdict for JSON
        export = {
            'total_lines': results['total_lines'],
            'levels': dict(results['levels']),
            'patterns': dict(results['patterns']),
            'top_errors': results['errors'].most_common(50),
            'hourly': {k: dict(v) for k, v in results['hourly'].items()}
        }
        with open(output_file, 'w') as f:
            json.dump(export, f, indent=2)
        print(f"JSON report saved to {output_file}")

def main():
    parser = argparse.ArgumentParser(description='Analyze log files for errors and patterns')
    parser.add_argument('path', help='Log file or folder path')
    parser.add_argument('--glob', default='*.log', help='File pattern if path is folder')
    parser.add_argument('--last-hours', type=int, help='Only analyze logs from last N hours')
    parser.add_argument('--since', help='Start date: YYYY-MM-DD or YYYY-MM-DD HH:MM:SS')
    parser.add_argument('--until', help='End date: YYYY-MM-DD or YYYY-MM-DD HH:MM:SS')
    parser.add_argument('--find', nargs='+', help='Custom regex patterns to count: Timeout "Connection refused"')
    parser.add_argument('--csv', metavar='FILE', help='Export summary to CSV')
    parser.add_argument('--json', metavar='FILE', help='Export full data to JSON')

    args = parser.parse_args()
    analyzer = LogAnalyzer()

    # Parse time filters
    since = until = None
    if args.last_hours:
        since = datetime.now() - timedelta(hours=args.last_hours)
    if args.since:
        since = datetime.fromisoformat(args.since)
    if args.until:
        until = datetime.fromisoformat(args.until)

    # Compile custom patterns
    patterns = {}
    if args.find:
        for i, pat in enumerate(args.find):
            name = pat if len(pat) < 30 else f"pattern_{i+1}"
            patterns[name] = re.compile(pat, re.I)

    # Run analysis
    path = Path(args.path)
    if path.is_file():
        results = analyzer.analyze_file(path, since, until, patterns)
    elif path.is_dir():
        res_list = analyzer.analyze_folder(path, args.glob, since=since, until=until, patterns=patterns)
        results = analyzer.merge_results(res_list)
    else:
        print(f"Path not found: {path}")
        return

    analyzer.print_report(results)

    if args.csv:
        analyzer.export_csv(results, args.csv)
    if args.json:
        analyzer.export_json(results, args.json)

if __name__ == '__main__':
    main()