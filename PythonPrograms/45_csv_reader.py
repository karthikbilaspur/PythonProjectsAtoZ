import json
import os
import csv
import statistics
from datetime import datetime
from collections import Counter, defaultdict
from pathlib import Path

HISTORY_FILE = "csv_analysis_history.json"

class CSVReader:
    """Full featured CSV analyzer with stats, types, and export"""

    def __init__(self):
        self.history = self.load_history()
        self.current_data = []
        self.current_headers = []
        self.current_file = None

    def load_history(self):
        """Load analysis history"""
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return []
        return []

    def save_history(self):
        """Save history"""
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(self.history[-50:], f, indent=2)

    def add_to_history(self, data):
        """Record analysis"""
        entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            **data
        }
        self.history.append(entry)
        self.save_history()

    def display_menu(self):
        """Main menu"""
        file_info = f"Loaded: {os.path.basename(self.current_file)}" if self.current_file else "No file loaded"
        rows = len(self.current_data)
        cols = len(self.current_headers)

        print("\n" + "="*60)
        print(" CSV READER SUMMARY")
        print("="*60)
        print(f"{file_info} | Rows: {rows} | Cols: {cols}")
        print("-" * 60)
        print("1. Load CSV File")
        print("2. Show Basic Info: Rows, Cols, Headers")
        print("3. Column Statistics: All columns")
        print("4. Single Column Stats: Detailed")
        print("5. Data Types Detection")
        print("6. Null/Empty Value Report")
        print("7. Unique Values Count")
        print("8. Top N Values: Most frequent")
        print("9. Filter Rows: By condition")
        print("10. Group By Column: Sum/Average")
        print("11. Export Summary to.txt")
        print("12. Export Summary to JSON")
        print("13. View History")
        print("14. Quit")
        print("="*60)

    def get_file_path(self, prompt="Enter path to.csv file: "):
        """Get and validate CSV file path"""
        while True:
            path = input(prompt).strip().strip('"')
            if not path:
                print("Path cannot be empty.")
                continue
            if not os.path.exists(path):
                print(f"File not found: {path}")
                retry = input("Try again? y/n: ").lower()
                if retry!= 'y':
                    return None
                continue
            if not path.lower().endswith('.csv'):
                print("Warning: File doesn't have.csv extension")
                cont = input("Continue anyway? y/n: ").lower()
                if cont!= 'y':
                    continue
            return os.path.abspath(path)

    def detect_delimiter(self, filepath):
        """Try to detect CSV delimiter"""
        with open(filepath, 'r', encoding='utf-8-sig', errors='ignore') as f:
            sample = f.read(4096)
            sniffer = csv.Sniffer()
            try:
                dialect = sniffer.sniff(sample, delimiters=',;\t|')
                return dialect.delimiter
            except:
                return ',' # Default to comma

    def try_parse_number(self, value):
        """Try to parse as int or float"""
        if not value or not value.strip():
            return None
        try:
            # Remove commas in numbers like 1,234.56
            cleaned = value.replace(',', '')
            if '.' in cleaned:
                return float(cleaned)
            return int(cleaned)
        except ValueError:
            return None

    def try_parse_date(self, value):
        """Try common date formats"""
        if not value or not value.strip():
            return None
        date_formats = [
            "%Y-%m-%d", "%Y/%m/%d", "%d-%m-%Y", "%d/%m/%Y",
            "%m/%d/%Y", "%Y-%m-%d %H:%M:%S", "%d-%m-%Y %H:%M"
        ]
        for fmt in date_formats:
            try:
                return datetime.strptime(value.strip(), fmt)
            except ValueError:
                continue
        return None

    def detect_column_type(self, values):
        """Detect if column is numeric, date, or text"""
        non_empty = [v for v in values if v and str(v).strip()]
        if not non_empty:
            return "empty"

        # Check if all/most are numbers
        numeric_count = sum(1 for v in non_empty if self.try_parse_number(str(v)) is not None)
        if numeric_count / len(non_empty) > 0.9:
            # Check if integers or floats
            if all(isinstance(self.try_parse_number(str(v)), int) for v in non_empty if self.try_parse_number(str(v)) is not None):
                return "integer"
            return "float"

        # Check if all/most are dates
        date_count = sum(1 for v in non_empty if self.try_parse_date(str(v)) is not None)
        if date_count / len(non_empty) > 0.9:
            return "date"

        # Check if boolean-like
        unique_lower = set(str(v).strip().lower() for v in non_empty)
        if unique_lower.issubset({'true', 'false', 'yes', 'no', '1', '0', 'y', 'n'}):
            return "boolean"

        return "text"

    # ---------------- Feature 1: Load CSV ----------------
    def load_csv(self):
        """Load CSV file into memory"""
        print("\n--- Load CSV File ---")
        filepath = self.get_file_path()
        if not filepath:
            return

        delimiter = self.detect_delimiter(filepath)
        print(f"Detected delimiter: '{delimiter}'")

        try:
            with open(filepath, 'r', encoding='utf-8-sig', errors='ignore') as f:
                reader = csv.reader(f, delimiter=delimiter)
                rows = list(reader)

            if not rows:
                print("CSV file is empty.")
                return

            self.current_headers = rows[0]
            self.current_data = rows[1:]
            self.current_file = filepath

            print(f"\nLoaded successfully!")
            print(f"File: {os.path.basename(filepath)}")
            print(f"Rows: {len(self.current_data):,}")
            print(f"Columns: {len(self.current_headers)}")
            print(f"Headers: {', '.join(self.current_headers[:5])}{'...' if len(self.current_headers) > 5 else ''}")

            self.add_to_history({
                "mode": "Load",
                "file": os.path.basename(filepath),
                "rows": len(self.current_data),
                "cols": len(self.current_headers)
            })

        except Exception as e:
            print(f"Error loading CSV: {e}")

    # ---------------- Feature 2: Basic Info ----------------
    def show_basic_info(self):
        """Show rows, cols, headers, memory size"""
        if not self.current_data:
            print("\nNo CSV loaded. Use option 1 first.")
            return

        file_size = os.path.getsize(self.current_file) if self.current_file else 0

        print(f"\n--- Basic Info: {os.path.basename(self.current_file)} ---")
        print("-" * 60)
        print(f"File Path: {self.current_file}")
        print(f"File Size: {file_size:,} bytes ({file_size/1024:.1f} KB)")
        print(f"Rows: {len(self.current_data):,}")
        print(f"Columns: {len(self.current_headers)}")
        print(f"\nHeaders:")
        for i, header in enumerate(self.current_headers, 1):
            print(f" {i:2}. {header}")

        # Preview first 3 rows
        print(f"\nFirst 3 rows:")
        print("-" * 60)
        for i, row in enumerate(self.current_data[:3], 1):
            row_preview = [str(cell)[:20] for cell in row[:5]]
            if len(row) > 5:
                row_preview.append("...")
            print(f"{i}. {' | '.join(row_preview)}")
        print("-" * 60)

    # ---------------- Feature 3: All Column Stats ----------------
    def calculate_column_stats(self, col_idx):
        """Calculate stats for one column"""
        header = self.current_headers[col_idx]
        values = [row[col_idx] if col_idx < len(row) else "" for row in self.current_data]

        # Clean values
        str_values = [str(v).strip() for v in values]
        non_empty = [v for v in str_values if v]

        col_type = self.detect_column_type(values)

        stats = {
            "name": header,
            "type": col_type,
            "total": len(values),
            "non_empty": len(non_empty),
            "empty": len(values) - len(non_empty),
            "unique": len(set(non_empty))
        }

        if col_type in ["integer", "float"]:
            numbers = [self.try_parse_number(v) for v in non_empty]
            numbers = [n for n in numbers if n is not None]
            if numbers:
                stats["min"] = min(numbers)
                stats["max"] = max(numbers)
                stats["sum"] = sum(numbers)
                stats["avg"] = statistics.mean(numbers)
                stats["median"] = statistics.median(numbers)
                if len(numbers) > 1:
                    stats["stdev"] = statistics.stdev(numbers)

        elif col_type == "text":
            if non_empty:
                lengths = [len(v) for v in non_empty]
                stats["min_len"] = min(lengths)
                stats["max_len"] = max(lengths)
                stats["avg_len"] = statistics.mean(lengths)

        elif col_type == "date":
            dates = [self.try_parse_date(v) for v in non_empty]
            dates = [d for d in dates if d is not None]
            if dates:
                stats["min_date"] = min(dates).strftime("%Y-%m-%d")
                stats["max_date"] = max(dates).strftime("%Y-%m-%d")
                stats["date_range_days"] = (max(dates) - min(dates)).days

        return stats

    def show_all_column_stats(self):
        """Show stats for all columns"""
        if not self.current_data:
            print("\nNo CSV loaded. Use option 1 first.")
            return

        print(f"\n--- Column Statistics ---")
        print("-" * 90)
        print(f"{'Column':<20} | {'Type':<8} | {'NonEmpty':>8} | {'Unique':>7} | {'Stats'}")
        print("-" * 90)

        for i in range(len(self.current_headers)):
            stats = self.calculate_column_stats(i)

            stats_str = ""
            if stats['type'] in ["integer", "float"]:
                stats_str = f"Avg: {stats.get('avg', 0):.2f}, Min: {stats.get('min', 0)}, Max: {stats.get('max', 0)}"
            elif stats['type'] == "text":
                stats_str = f"Avg Len: {stats.get('avg_len', 0):.1f}"
            elif stats['type'] == "date":
                stats_str = f"{stats.get('min_date', '')} to {stats.get('max_date', '')}"

            print(f"{stats['name'][:20]:<20} | {stats['type']:<8} | {stats['non_empty']:>8} | "
                  f"{stats['unique']:>7} | {stats_str}")

        print("-" * 90)

    # ---------------- Feature 4: Single Column Detailed ----------------
    def single_column_stats(self):
        """Detailed stats for one column"""
        if not self.current_data:
            print("\nNo CSV loaded. Use option 1 first.")
            return

        print("\n--- Single Column Stats ---")
        for i, header in enumerate(self.current_headers, 1):
            print(f"{i}. {header}")

        choice = self.get_int(f"Pick 1-{len(self.current_headers)}: ", 1, len(self.current_headers))
        col_idx = choice - 1

        stats = self.calculate_column_stats(col_idx)
        values = [row[col_idx] if col_idx < len(row) else "" for row in self.current_data]
        non_empty = [str(v).strip() for v in values if str(v).strip()]

        print("\n" + "="*60)
        print(f" COLUMN: {stats['name']}")
        print("="*60)
        print(f"Type: {stats['type']}")
        print(f"Total Rows: {stats['total']:,}")
        print(f"Non-Empty: {stats['non_empty']:,} ({stats['non_empty']/stats['total']*100:.1f}%)")
        print(f"Empty/Null: {stats['empty']:,}")
        print(f"Unique Values: {stats['unique']:,}")

        if stats['type'] in ["integer", "float"]:
            print(f"\nNumeric Stats:")
            print(f" Min: {stats.get('min', 'N/A')}")
            print(f" Max: {stats.get('max', 'N/A')}")
            print(f" Sum: {stats.get('sum', 'N/A'):,.2f}")
            print(f" Average: {stats.get('avg', 'N/A'):.4f}")
            print(f" Median: {stats.get('median', 'N/A'):.4f}")
            if 'stdev' in stats:
                print(f" Std Dev: {stats['stdev']:.4f}")

        elif stats['type'] == "text":
            print(f"\nText Stats:")
            print(f" Min Length: {stats.get('min_len', 'N/A')}")
            print(f" Max Length: {stats.get('max_len', 'N/A')}")
            print(f" Avg Length: {stats.get('avg_len', 'N/A'):.1f}")

            # Most common values
            counter = Counter(non_empty)
            print(f"\nTop 5 Most Common:")
            for val, count in counter.most_common(5):
                display = val[:40] + "..." if len(val) > 40 else val
                print(f" '{display}': {count} times")

        elif stats['type'] == "date":
            print(f"\nDate Stats:")
            print(f" Earliest: {stats.get('min_date', 'N/A')}")
            print(f" Latest: {stats.get('max_date', 'N/A')}")
            print(f" Range: {stats.get('date_range_days', 'N/A')} days")

        print("="*60)

    # ---------------- Feature 5: Data Types ----------------
    def show_data_types(self):
        """Show detected type for each column"""
        if not self.current_data:
            print("\nNo CSV loaded. Use option 1 first.")
            return

        print(f"\n--- Data Type Detection ---")
        print("-" * 50)
        print(f"{'Column':<25} | {'Detected Type':<15} | {'Sample'}")
        print("-" * 50)

        for i, header in enumerate(self.current_headers):
            stats = self.calculate_column_stats(i)
            # Get sample value
            sample = ""
            for row in self.current_data:
                if i < len(row) and str(row[i]).strip():
                    sample = str(row[i])[:20]
                    break

            print(f"{header[:25]:<25} | {stats['type']:<15} | {sample}")

        print("-" * 50)

    # ---------------- Feature 6: Null Report ----------------
    def null_report(self):
        """Report null/empty values per column"""
        if not self.current_data:
            print("\nNo CSV loaded. Use option 1 first.")
            return

        print(f"\n--- Null/Empty Value Report ---")
        print("-" * 60)
        print(f"{'Column':<25} | {'Empty':>8} | {'%':>7} | {'Bar'}")
        print("-" * 60)

        total_rows = len(self.current_data)
        for i, header in enumerate(self.current_headers):
            empty_count = sum(1 for row in self.current_data
                              if i >= len(row) or not str(row[i]).strip())
            pct = (empty_count / total_rows * 100) if total_rows > 0 else 0
            bar = '█' * int(pct / 5) # Scale
            print(f"{header[:25]:<25} | {empty_count:>8} | {pct:>6.1f}% | {bar}")

        print("-" * 60)

    # ---------------- Feature 7: Unique Values ----------------
    def unique_values_count(self):
        """Show unique value count per column"""
        if not self.current_data:
            print("\nNo CSV loaded. Use option 1 first.")
            return

        print(f"\n--- Unique Values Count ---")
        print("-" * 50)
        print(f"{'Column':<25} | {'Unique':>8} | {'%':>7}")
        print("-" * 50)

        total_rows = len(self.current_data)
        for i, header in enumerate(self.current_headers):
            values = [str(row[i]).strip() for row in self.current_data
                      if i < len(row) and str(row[i]).strip()]
            unique = len(set(values))
            pct = (unique / total_rows * 100) if total_rows > 0 else 0
            print(f"{header[:25]:<25} | {unique:>8} | {pct:>6.1f}%")

        print("-" * 50)

    # ---------------- Feature 8: Top N Values ----------------
    def top_n_values(self):
        """Show most frequent values in column"""
        if not self.current_data:
            print("\nNo CSV loaded. Use option 1 first.")
            return

        print("\n--- Top N Values ---")
        for i, header in enumerate(self.current_headers, 1):
            print(f"{i}. {header}")

        choice = self.get_int(f"Pick column 1-{len(self.current_headers)}: ", 1, len(self.current_headers))
        col_idx = choice - 1

        n = self.get_int("Show top N values (1-20): ", 1, 20)

        values = [str(row[col_idx]).strip() for row in self.current_data
                  if col_idx < len(row) and str(row[col_idx]).strip()]

        counter = Counter(values)

        print(f"\n--- Top {n} Values in '{self.current_headers[col_idx]}' ---")
        print("-" * 60)
        print(f"{'Value':<40} | {'Count':>6} | {'%':>6}")
        print("-" * 60)

        total = len(values)
        for val, count in counter.most_common(n):
            display = val[:40]
            pct = (count / total * 100) if total > 0 else 0
            print(f"{display:<40} | {count:>6} | {pct:>5.1f}%")

        print("-" * 60)

    # ---------------- Feature 9: Filter Rows ----------------
    def filter_rows(self):
        """Filter rows by condition"""
        if not self.current_data:
            print("\nNo CSV loaded. Use option 1 first.")
            return

        print("\n--- Filter Rows ---")
        for i, header in enumerate(self.current_headers, 1):
            print(f"{i}. {header}")

        col_choice = self.get_int(f"Pick column 1-{len(self.current_headers)}: ", 1, len(self.current_headers))
        col_idx = col_choice - 1
        col_name = self.current_headers[col_idx]

        print("\nOperators: ==!= > < >= <= contains")
        operator = input("Operator: ").strip()

        if operator not in ['==', '!=', '>', '<', '>=', '<=', 'contains']:
            print("Invalid operator.")
            return

        value = input("Value to compare: ").strip()

        # Filter
        filtered = []
        col_type = self.detect_column_type([row[col_idx] if col_idx < len(row) else ""
                                            for row in self.current_data])

        for row in self.current_data:
            if col_idx >= len(row):
                continue

            cell_val = str(row[col_idx]).strip()

            # Try numeric comparison if possible
            if col_type in ["integer", "float"] and operator!= 'contains':
                try:
                    cell_num = float(cell_val.replace(',', ''))
                    compare_num = float(value.replace(',', ''))

                    if operator == '==' and cell_num == compare_num:
                        filtered.append(row)
                    elif operator == '!=' and cell_num!= compare_num:
                        filtered.append(row)
                    elif operator == '>' and cell_num > compare_num:
                        filtered.append(row)
                    elif operator == '<' and cell_num < compare_num:
                        filtered.append(row)
                    elif operator == '>=' and cell_num >= compare_num:
                        filtered.append(row)
                    elif operator == '<=' and cell_num <= compare_num:
                        filtered.append(row)
                except ValueError:
                    continue
            else:
                # String comparison
                if operator == '==' and cell_val == value:
                    filtered.append(row)
                elif operator == '!=' and cell_val!= value:
                    filtered.append(row)
                elif operator == 'contains' and value.lower() in cell_val.lower():
                    filtered.append(row)

        print(f"\n--- Found {len(filtered)} Rows ---")
        print("-" * 80)
        for row in filtered[:20]: # Show first 20
            row_preview = [str(cell)[:15] for cell in row[:5]]
            if len(row) > 5:
                row_preview.append("...")
            print(' | '.join(row_preview))
        if len(filtered) > 20:
            print(f"... and {len(filtered) - 20} more")
        print("-" * 80)

    # ---------------- Feature 10: Group By ----------------
    def group_by_column(self):
        """Group by column and aggregate"""
        if not self.current_data:
            print("\nNo CSV loaded. Use option 1 first.")
            return

        print("\n--- Group By Column ---")
        for i, header in enumerate(self.current_headers, 1):
            print(f"{i}. {header}")

        group_col = self.get_int(f"Group by column 1-{len(self.current_headers)}: ", 1, len(self.current_headers)) - 1

        # Find numeric columns for aggregation
        numeric_cols = []
        for i, header in enumerate(self.current_headers):
            col_type = self.detect_column_type([row[i] if i < len(row) else "" for row in self.current_data])
            if col_type in ["integer", "float"]:
                numeric_cols.append((i, header))

        if not numeric_cols:
            print("No numeric columns found to aggregate.")
            return

        print("\nNumeric columns to aggregate:")
        for i, (idx, header) in enumerate(numeric_cols, 1):
            print(f"{i}. {header}")

        agg_choice = self.get_int(f"Pick 1-{len(numeric_cols)}: ", 1, len(numeric_cols))
        agg_col_idx, agg_col_name = numeric_cols[agg_choice - 1]

        # Group and aggregate
        groups = defaultdict(list)
        for row in self.current_data:
            if group_col < len(row) and agg_col_idx < len(row):
                group_val = str(row[group_col]).strip()
                num_val = self.try_parse_number(str(row[agg_col_idx]))
                if num_val is not None:
                    groups[group_val].append(num_val)

        # Calculate stats per group
        print(f"\n--- Grouped by '{self.current_headers[group_col]}' ---")
        print("-" * 70)
        print(f"{'Group':<25} | {'Count':>6} | {'Sum':>12} | {'Avg':>10}")
        print("-" * 70)

        for group_val, numbers in sorted(groups.items(), key=lambda x: sum(x[1]), reverse=True):
            count = len(numbers)
            total = sum(numbers)
            avg = total / count if count > 0 else 0
            display = group_val[:25]
            print(f"{display:<25} | {count:>6} | {total:>12.2f} | {avg:>10.2f}")

        print("-" * 70)

    # ---------------- Features 11-12: Export ----------------
    def export_summary_txt(self):
        """Export summary report to.txt"""
        if not self.current_data:
            print("\nNo CSV loaded. Use option 1 first.")
            return

        filename = f"csv_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"

        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(f"CSV SUMMARY REPORT\n")
                f.write(f"File: {os.path.basename(self.current_file)}\n")
                f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("="*60 + "\n\n")

                f.write(f"Rows: {len(self.current_data):,}\n")
                f.write(f"Columns: {len(self.current_headers)}\n\n")

                f.write("COLUMN STATISTICS\n")
                f.write("-" * 60 + "\n")
                for i in range(len(self.current_headers)):
                    stats = self.calculate_column_stats(i)
                    f.write(f"\n{stats['name']} ({stats['type']})\n")
                    f.write(f" Non-Empty: {stats['non_empty']:,} / {stats['total']:,}\n")
                    f.write(f" Unique: {stats['unique']:,}\n")

                    if stats['type'] in ["integer", "float"]:
                        f.write(f" Min: {stats.get('min', 'N/A')}\n")
                        f.write(f" Max: {stats.get('max', 'N/A')}\n")
                        f.write(f" Avg: {stats.get('avg', 'N/A'):.4f}\n")
                        f.write(f" Sum: {stats.get('sum', 'N/A'):,.2f}\n")

            print(f"\nExported summary to: {filename}")
        except Exception as e:
            print(f"Error exporting: {e}")

    def export_summary_json(self):
        """Export summary to JSON"""
        if not self.current_data:
            print("\nNo CSV loaded. Use option 1 first.")
            return

        filename = f"csv_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        summary = {
            "file": os.path.basename(self.current_file),
            "generated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "rows": len(self.current_data),
            "columns": len(self.current_headers),
            "column_stats": []
        }

        for i in range(len(self.current_headers)):
            stats = self.calculate_column_stats(i)
            # Convert non-serializable types
            clean_stats = {}
            for k, v in stats.items():
                if isinstance(v, (int, float, str, list, dict, bool)) or v is None:
                    clean_stats[k] = v
                else:
                    clean_stats[k] = str(v)
            summary["column_stats"].append(clean_stats)

        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(summary, f, indent=2)
            print(f"\nExported summary to: {filename}")
        except Exception as e:
            print(f"Error exporting: {e}")

    # ---------------- Feature 13: History ----------------
    def view_history(self):
        """Show analysis history"""
        if not self.history:
            print("\nNo history yet.")
            return

        print(f"\n--- Analysis History (Last {len(self.history)}) ---")
        print("-" * 70)
        for i, entry in enumerate(reversed(self.history), 1):
            print(f"{i}. [{entry['timestamp']}] {entry['mode']}")
            if 'file' in entry:
                print(f" File: {entry['file']}")
            if 'rows' in entry:
                print(f" Rows: {entry['rows']:,}")
            print()
        print("-" * 70)

    def get_int(self, prompt, min_val=None, max_val=None):
        """Helper for integer input"""
        while True:
            try:
                val = int(input(prompt).strip())
                if min_val is not None and val < min_val:
                    print(f"Must be at least {min_val}")
                    continue
                if max_val is not None and val > max_val:
                    print(f"Must be at most {max_val}")
                    continue
                return val
            except ValueError:
                print("Invalid number.")

    def run(self):
        """Main program loop"""
        print("Welcome to CSV Reader Summary!")
        print("Load CSV, analyze columns, get stats, export reports.")

        while True:
            self.display_menu()
            choice = input("Choose 1-14: ").strip()

            if choice == "1":
                self.load_csv()
            elif choice == "2":
                self.show_basic_info()
            elif choice == "3":
                self.show_all_column_stats()
            elif choice == "4":
                self.single_column_stats()
            elif choice == "5":
                self.show_data_types()
            elif choice == "6":
                self.null_report()
            elif choice == "7":
                self.unique_values_count()
            elif choice == "8":
                self.top_n_values()
            elif choice == "9":
                self.filter_rows()
            elif choice == "10":
                self.group_by_column()
            elif choice == "11":
                self.export_summary_txt()
            elif choice == "12":
                self.export_summary_json()
            elif choice == "13":
                self.view_history()
            elif choice == "14":
                print("\nHistory saved. Goodbye!")
                break
            else:
                print("Please pick 1-14.")

            input("\nPress Enter to continue...")

if __name__ == "__main__":
    app = CSVReader()
    app.run()