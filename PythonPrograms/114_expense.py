#!/usr/bin/env python3
"""
Pie Chart Expense Plot
Visualize CSV expenses by category with matplotlib.
Usage: python expense_pie.py expenses.csv
       python expense_pie.py expenses.csv --title "March 2026" --save march.png
       python expense_pie.py --interactive
"""

import matplotlib.pyplot as plt
import argparse
import csv
import sys
import os
from collections import defaultdict
from datetime import datetime

# === CONFIG ===
DEFAULT_FIGSIZE = (10, 8)
DEFAULT_DPI = 120
SAVE_FOLDER = "expense_charts"
COLORS = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', '#98D8C8', '#F7DC6F',
          '#BB8FCE', '#85C1E2', '#F8B500', '#6C5B7B', '#C06C84', '#F67280']
OTHERS_THRESHOLD = 0.03 # Group categories < 3% into "Others"
# === END CONFIG ===

class ExpensePieChart:
    def __init__(self):
        self.fig = None
        self.ax = None
        self.data = defaultdict(float) # {category: amount}
        self.setup_folder()

    def setup_folder(self):
        if not os.path.exists(SAVE_FOLDER):
            os.makedirs(SAVE_FOLDER)

    def load_csv(self, filepath, category_col="category", amount_col="amount", date_col=None,
                 start_date=None, end_date=None):
        """Load expenses from CSV. Flexible column names."""
        self.data.clear()
        total_rows = 0
        skipped_rows = 0

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)

                # Try to detect column names if not exact match
                fieldnames = [f.lower().strip() for f in reader.fieldnames]

                # Find category column
                cat_key = None
                for possible in [category_col, 'category', 'cat', 'type', 'expense_type', 'description']:
                    if possible in reader.fieldnames:
                        cat_key = possible
                        break
                    if possible in fieldnames:
                        idx = fieldnames.index(possible)
                        cat_key = reader.fieldnames[idx]
                        break
                if not cat_key:
                    raise ValueError(f"Category column not found. Tried: {category_col}, category, type")

                # Find amount column
                amt_key = None
                for possible in [amount_col, 'amount', 'amt', 'cost', 'price', 'value', 'expense']:
                    if possible in reader.fieldnames:
                        amt_key = possible
                        break
                    if possible in fieldnames:
                        idx = fieldnames.index(possible)
                        amt_key = reader.fieldnames[idx]
                        break
                if not amt_key:
                    raise ValueError(f"Amount column not found. Tried: {amount_col}, amount, cost")

                # Find date column if filtering
                date_key = None
                if date_col or start_date or end_date:
                    for possible in [date_col, 'date', 'day', 'time', 'timestamp']:
                        if possible and possible in reader.fieldnames:
                            date_key = possible
                            break
                        if possible and possible in fieldnames:
                            idx = fieldnames.index(possible)
                            date_key = reader.fieldnames[idx]
                            break

                # Parse dates
                start_dt = datetime.strptime(start_date, "%Y-%m-%d") if start_date else None
                end_dt = datetime.strptime(end_date, "%Y-%m-%d") if end_date else None

                for row_num, row in enumerate(reader, 2):
                    total_rows += 1
                    try:
                        category = row[cat_key].strip()
                        if not category:
                            category = "Uncategorized"

                        amount_str = row[amt_key].strip().replace('$', '').replace(',', '')
                        amount = float(amount_str)
                        if amount < 0:
                            amount = abs(amount) # treat negative as positive expense

                        # Date filter
                        if date_key and (start_dt or end_dt):
                            date_str = row.get(date_key, '').strip()
                            if not date_str:
                                skipped_rows += 1
                                continue
                            # Try common formats
                            row_date = None
                            for fmt in ["%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%Y/%m/%d"]:
                                try:
                                    row_date = datetime.strptime(date_str, fmt)
                                    break
                                except ValueError:
                                    continue
                            if not row_date:
                                skipped_rows += 1
                                continue
                            if start_dt and row_date < start_dt:
                                skipped_rows += 1
                                continue
                            if end_dt and row_date > end_dt:
                                skipped_rows += 1
                                continue

                        self.data[category] += amount

                    except (ValueError, KeyError) as e:
                        skipped_rows += 1
                        continue

            print(f"Loaded {len(self.data)} categories from {total_rows} rows. Skipped: {skipped_rows}")
            return True

        except FileNotFoundError:
            print(f"Error: File not found: {filepath}")
            return False
        except Exception as e:
            print(f"Error loading CSV: {e}")
            return False

    def add_expense(self, category, amount):
        """Manually add expense"""
        self.data[category.strip()] += float(amount)

    def get_processed_data(self):
        """Group small categories into Others, sort by value"""
        if not self.data:
            return [], []

        total = sum(self.data.values())
        if total == 0:
            return [], []

        # Sort descending
        sorted_items = sorted(self.data.items(), key=lambda x: x[1], reverse=True)

        labels = []
        values = []
        others_sum = 0

        for cat, val in sorted_items:
            if val / total < OTHERS_THRESHOLD and len(sorted_items) > 5:
                others_sum += val
            else:
                labels.append(cat)
                values.append(val)

        if others_sum > 0:
            labels.append("Others")
            values.append(others_sum)

        return labels, values

    def plot(self, title="Expense Breakdown", save_path=None, show_legend=True,
             show_total=True, explode_largest=False, figsize=DEFAULT_FIGSIZE):

        labels, values = self.get_processed_data()
        if not values:
            print("Error: No data to plot")
            return

        total = sum(values)
        self.fig, self.ax = plt.subplots(figsize=figsize)

        # Explode largest slice
        explode = [0] * len(values)
        if explode_largest and values:
            explode[0] = 0.1

        # Format labels with percentage
        def autopct_format(pct):
            val = pct * total / 100
            return f"{pct:.1f}%\n${val:,.0f}"

        wedges, texts, autotexts = self.ax.pie(
            values,
            labels=labels,
            autopct=autopct_format,
            startangle=90,
            colors=COLORS[:len(values)],
            explode=explode,
            shadow=False,
            wedgeprops={'edgecolor': 'white', 'linewidth': 1}
        )

        # Style text
        for text in texts:
            text.set_fontsize(10)
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontsize(9)
            autotext.set_fontweight('bold')

        # Title with total
        if show_total:
            title = f"{title}\nTotal: ${total:,.2f}"
        self.ax.set_title(title, fontsize=16, fontweight='bold', pad=20)

        # Legend
        if show_legend and len(labels) <= 12:
            self.ax.legend(wedges, labels, title="Categories", loc="center left", bbox_to_anchor=(1, 0, 0.5, 1))

        self.ax.axis('equal') # Ensure circle
        plt.tight_layout()

        if save_path:
            self.save(save_path)
        else:
            plt.show()

    def save(self, filepath):
        """Save chart to file"""
        if not self.fig:
            print("No chart to save")
            return
        if not any(filepath.lower().endswith(ext) for ext in ['.png', '.pdf', '.svg', '.jpg']):
            filepath += '.png'
        try:
            self.fig.savefig(filepath, dpi=DEFAULT_DPI, bbox_inches='tight')
            print(f"Chart saved: {filepath}")
        except Exception as e:
            print(f"Error saving chart: {e}")

    def print_summary(self):
        """Print text summary to console"""
        if not self.data:
            print("No data loaded")
            return

        total = sum(self.data.values())
        sorted_items = sorted(self.data.items(), key=lambda x: x[1], reverse=True)

        print("\n" + "=" * 60)
        print(" EXPENSE SUMMARY")
        print("=" * 60)
        print(f"{'Category':<25} {'Amount':<15} {'Percent'}")
        print("-" * 60)
        for cat, val in sorted_items:
            pct = val / total * 100
            print(f"{cat:<25} ${val:>12,.2f} {pct:>6.1f}%")
        print("-" * 60)
        print(f"{'TOTAL':<25} ${total:>12,.2f} {100:>6.1f}%")
        print("=" * 60 + "\n")

def interactive_mode():
    """CLI loop for plotting expenses"""
    print("=" * 60)
    print(" EXPENSE PIE CHART - Interactive Mode")
    print("=" * 60)
    chart = ExpensePieChart()

    while True:
        try:
            print("\nOptions: 1.Load CSV 2.Add expense 3.Plot 4.Summary 5.Quit")
            choice = input("Choice: ").strip()

            if choice == '5' or choice.lower() in ['q', 'quit']:
                break

            elif choice == '1':
                filepath = input("CSV filepath: ").strip()
                cat_col = input("Category column [category]: ").strip() or "category"
                amt_col = input("Amount column [amount]: ").strip() or "amount"
                start = input("Start date YYYY-MM-DD [blank=all]: ").strip() or None
                end = input("End date YYYY-MM-DD [blank=all]: ").strip() or None
                chart.load_csv(filepath, cat_col, amt_col, start_date=start, end_date=end)

            elif choice == '2':
                cat = input("Category: ").strip()
                amt = input("Amount: ").strip()
                try:
                    chart.add_expense(cat, float(amt))
                    print(f"Added: {cat} ${float(amt):.2f}")
                except ValueError:
                    print("Invalid amount")

            elif choice == '3':
                if not chart.data:
                    print("No data. Load CSV or add expenses first.")
                    continue
                title = input("Chart title [Expense Breakdown]: ").strip() or "Expense Breakdown"
                save = input("Save to file? Enter path or blank to display: ").strip()
                explode = input("Explode largest slice? [y/N]: ").strip().lower() == 'y'
                chart.plot(title=title, save_path=save or None, explode_largest=explode)

            elif choice == '4':
                chart.print_summary()

        except KeyboardInterrupt:
            print("\nExiting...")
            break
        except Exception as e:
            print(f"Error: {e}")

def main():
    parser = argparse.ArgumentParser(
        description="Pie Chart Expense Plot from CSV",
        epilog="CSV needs 'category' and 'amount' columns. Example: python expense_pie.py data.csv --save out.png"
    )
    parser.add_argument("csv_file", nargs="?", help="CSV file with expenses")
    parser.add_argument("--title", default="Expense Breakdown", help="Chart title")
    parser.add_argument("--category-col", default="category", help="Category column name")
    parser.add_argument("--amount-col", default="amount", help="Amount column name")
    parser.add_argument("--start-date", help="Filter start date YYYY-MM-DD")
    parser.add_argument("--end-date", help="Filter end date YYYY-MM-DD")
    parser.add_argument("--save", help="Save to file: chart.png/pdf/svg")
    parser.add_argument("--no-legend", action="store_true", help="Hide legend")
    parser.add_argument("--explode", action="store_true", help="Explode largest slice")
    parser.add_argument("-i", "--interactive", action="store_true", help="Interactive mode")
    parser.add_argument("--summary", action="store_true", help="Print text summary and exit")
    args = parser.parse_args()

    chart = ExpensePieChart()

    if args.interactive:
        interactive_mode()
        return

    if not args.csv_file:
        interactive_mode()
        return

    if not chart.load_csv(args.csv_file, args.category_col, args.amount_col,
                          start_date=args.start_date, end_date=args.end_date):
        return

    if args.summary:
        chart.print_summary()
        return

    chart.plot(title=args.title, save_path=args.save, show_legend=not args.no_legend,
               explode_largest=args.explode)

if __name__ == "__main__":
    main()