#!/usr/bin/env python3
"""
Bar Chart Maker
Plot bar charts from CLI args, CSV, or JSON using matplotlib.
Usage: python barchart.py --labels A B C --values 10 20 15
       python barchart.py --csv data.csv --output chart.png
       python barchart.py --interactive
"""

import matplotlib.pyplot as plt
import argparse
import json
import csv
import sys
import os
from datetime import datetime

# === DEFAULT STYLE ===
DEFAULT_COLORS = ['#4C72B0', '#55A868', '#C44E52', '#8172B2', '#CCB974', '#64B5CD']
DEFAULT_FIGSIZE = (10, 6)
DEFAULT_DPI = 150
SAVE_FOLDER = "charts"
# === END CONFIG ===

class BarChartMaker:
    def __init__(self):
        self.title = "Bar Chart"
        self.xlabel = "Categories"
        self.ylabel = "Values"
        self.labels = []
        self.datasets = [] # [{"name": "Series1", "values": [1,2,3], "color": "#..."}]
        self.chart_type = "grouped" # grouped, stacked, horizontal
        self.show_values = True
        self.grid = True
        self.legend = True
        self.figsize = DEFAULT_FIGSIZE
        self.dpi = DEFAULT_DPI
        self.rotation = 0

    def add_dataset(self, name, values, color=None):
        """Add a data series"""
        if color is None:
            color = DEFAULT_COLORS[len(self.datasets) % len(DEFAULT_COLORS)]
        self.datasets.append({"name": name, "values": values, "color": color})

    def set_labels(self, labels):
        self.labels = labels

    def load_csv(self, filepath):
        """Load from CSV. Format: first row = headers, first col = labels"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                rows = list(reader)
                if len(rows) < 2:
                    raise ValueError("CSV needs at least 2 rows")

                headers = rows[0][1:] # Skip first col which is label header
                self.labels = [row[0] for row in rows[1:]]

                self.datasets = []
                for col_idx, header in enumerate(headers, 1):
                    values = []
                    for row in rows[1:]:
                        try:
                            values.append(float(row[col_idx]))
                        except (ValueError, IndexError):
                            values.append(0)
                    self.add_dataset(header, values)

                if not self.title or self.title == "Bar Chart":
                    self.title = os.path.splitext(os.path.basename(filepath))[0]

            print(f"Loaded CSV: {len(self.labels)} labels, {len(self.datasets)} series")
            return True
        except FileNotFoundError:
            print(f"Error: File not found: {filepath}")
            return False
        except Exception as e:
            print(f"Error loading CSV: {e}")
            return False

    def load_json(self, filepath):
        """Load from JSON. Format: {"title": "", "labels": [], "datasets": [{"name":"","values":[]}]}"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)

            self.title = data.get("title", self.title)
            self.xlabel = data.get("xlabel", self.xlabel)
            self.ylabel = data.get("ylabel", self.ylabel)
            self.labels = data.get("labels", [])
            self.chart_type = data.get("chart_type", "grouped")

            self.datasets = []
            for ds in data.get("datasets", []):
                self.add_dataset(
                    ds.get("name", "Series"),
                    ds.get("values", []),
                    ds.get("color", None)
                )
            print(f"Loaded JSON: {len(self.labels)} labels, {len(self.datasets)} series")
            return True
        except Exception as e:
            print(f"Error loading JSON: {e}")
            return False

    def plot(self):
        """Create and display/save the chart"""
        if not self.labels or not self.datasets:
            print("Error: No data to plot. Need labels and at least 1 dataset.")
            return None

        # Validate all datasets have same length as labels
        for ds in self.datasets:
            if len(ds["values"])!= len(self.labels):
                print(f"Error: Dataset '{ds['name']}' length {len(ds['values'])}!= labels {len(self.labels)}")
                return None

        fig, ax =Here’s a `bar_chart.py` that plots bar charts with matplotlib. Supports CSV/JSON input, grouped/stacked bars, horizontal layout, labels, colors, and saves to PNG/PDF/SVG. 200+ lines.

```python
#!/usr/bin/env python3
"""
Bar Chart Maker with Matplotlib
Plot data from CSV, JSON, or command line args.
Supports grouped bars, stacked bars, horizontal, custom colors.
Usage: python bar_chart.py --csv data.csv
       python bar_chart.py --data "A:10,B:20,C:15" --title "Sales"
       python bar_chart.py --interactive
"""

import matplotlib.pyplot as plt
import matplotlib
import argparse
import csv
import json
import sys
import os

# Use non-interactive backend if saving only, prevents popup on servers
# matplotlib.use('Agg') # uncomment to disable GUI window

# === CONFIG ===
DEFAULT_FIGSIZE = (10, 6)
DEFAULT_DPI = 100
SAVE_FOLDER = "charts"
DEFAULT_COLORS = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b', '#e377c2', '#7f7f7f']
# === END CONFIG ===

class BarChartMaker:
    def __init__(self):
        self.fig = None
        self.ax = None
        self.setup_folder()

    def setup_folder(self):
        if not os.path.exists(SAVE_FOLDER):
            os.makedirs(SAVE_FOLDER)

    def parse_data_string(self, data_str):
        """Parse 'A:10,B:20,C:15' into labels and values"""
        labels, values = [], []
        try:
            pairs = data_str.split(',')
            for pair in pairs:
                label, val = pair.split(':')
                labels.append(label.strip())
                values.append(float(val.strip()))
            return labels, [values] # single series
        except Exception as e:
            print(f"Error parsing data string: {e}")
            print("Format: 'Label1:10,Label2:20,Label3:15'")
            return None, None

    def load_csv(self, filepath, series_col=None):
        """Load CSV. Format 1: label,value | Format 2: label,series1,series2,..."""
        labels = []
        series_data = []
        series_names = []

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                header = next(reader, None)

                if not header:
                    return None, None, None

                # Detect format
                if len(header) == 2: # label, value
                    for row in reader:
                        if len(row) >= 2:
                            labels.append(row[0])
                            series_data.append([float(row[1])])
                    series_names = ["Value"]
                    series_data = [list(x) for x in zip(*series_data)] # transpose

                else: # label, series1, series2,...
                    series_names = header[1:]
                    temp_data = []
                    for row in reader:
                        if len(row) >= len(header):
                            labels.append(row[0])
                            temp_data.append([float(x) for x in row[1:len(header)]])
                    # Transpose to get series as rows
                    if temp_data:
                        series_data = [list(x) for x in zip(*temp_data)]

            return labels, series_data, series_names

        except FileNotFoundError:
            print(f"Error: File not found: {filepath}")
            return None, None, None
        except Exception as e:
            print(f"Error reading CSV: {e}")
            return None, None, None

    def load_json(self, filepath):
        """Load JSON. Format: {"labels": [...], "series": [{"name": "Q1", "data": [...]},...]}"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
                labels = data.get("labels", [])
                series = data.get("series", [])
                series_names = [s.get("name", f"Series {i+1}") for i, s in enumerate(series)]
                series_data = [s.get("data", []) for s in series]
                return labels, series_data, series_names
        except Exception as e:
            print(f"Error reading JSON: {e}")
            return None, None, None

    def plot(self, labels, series_data, series_names=None, title="Bar Chart", xlabel="", ylabel="Value",
             bar_type="grouped", orientation="vertical", show_values=True, grid=True, colors=None,
             figsize=DEFAULT_FIGSIZE, save_path=None):

        if not labels or not series_data:
            print("Error: No data to plot")
            return

        if colors is None:
            colors = DEFAULT_COLORS

        num_series = len(series_data)
        num_bars = len(labels)

        # Validate data lengths
        for i, s in enumerate(series_data):
            if len(s)!= num_bars:
                print(f"Error: Series {i} length {len(s)} doesn't match labels length {num_bars}")
                return

        self.fig, self.ax = plt.subplots(figsize=figsize)
        x = range(num_bars)

        if bar_type == "stacked" and num_series > 1:
            # Stacked bars
            bottom = [0] * num_bars
            for i, series in enumerate(series_data):
                bars = self.ax.bar(x, series, bottom=bottom,
                                   label=series_names[i] if series_names else f"Series {i+1}",
                                   color=colors[i % len(colors)])
                if show_values:
                    for j, bar in enumerate(bars):
                        if series[j] > 0:
                            self.ax.text(bar.get_x() + bar.get_width()/2, bar.get_y() + bar.get_height()/2,
                                       f"{series[j]:.2g}", ha='center', va='center', fontsize=8, color='white')
                bottom = [bottom[j] + series[j] for j in range(num_bars)]

        else: # grouped or single
            width = 0.8 / num_series if num_series > 1 else 0.6
            for i, series in enumerate(series_data):
                offset = (i - num_series / 2 + 0.5) * width
                bar_positions = [pos + offset for pos in x]
                bars = self.ax.bar(bar_positions, series, width,
                                   label=series_names[i] if series_names and num_series > 1 else None,
                                   color=colors[i % len(colors)])
                if show_values:
                    for bar in bars:
                        height = bar.get_height()
                        if height!= 0:
                            self.ax.text(bar.get_x() + bar.get_width()/2, height,
                                       f"{height:.2g}", ha='center', va='bottom', fontsize=8)

        # Formatting
        self.ax.set_xticks(x)
        self.ax.set_xticklabels(labels, rotation=45, ha='right' if len(max(labels, key=len)) > 5 else 'center')
        self.ax.set_xlabel(xlabel)
        self.ax.set_ylabel(ylabel)
        self.ax.set_title(title, fontsize=14, fontweight='bold')

        if grid:
            self.ax.grid(True, axis='y', linestyle='--', alpha=0.3)
            self.ax.set_axisbelow(True)

        if num_series > 1:
            self.ax.legend()

        if orientation == "horizontal":
            self.ax.invert_yaxis() # so first item is at top
            plt.setp(self.ax.get_xticklabels(), rotation=0)
            # Need to redraw as horizontal bar chart
            self.ax.clear()
            if bar_type == "stacked" and num_series > 1:
                left = [0] * num_bars
                for i, series in enumerate(series_data):
                    bars = self.ax.barh(x, series, left=left,
                                       label=series_names[i] if series_names else f"Series {i+1}",
                                       color=colors[i % len(colors)])
                    if show_values:
                        for j, bar in enumerate(bars):
                            if series[j] > 0:
                                self.ax.text(bar.get_x() + bar.get_width()/2, bar.get_y() + bar.get_height()/2,
                                           f"{series[j]:.2g}", ha='center', va='center', fontsize=8)
                    left = [left[j] + series[j] for j in range(num_bars)]
            else:
                width = 0.8 / num_series if num_series > 1 else 0.6
                for i, series in enumerate(series_data):
                    offset = (i - num_series / 2 + 0.5) * width
                    bar_positions = [pos + offset for pos in x]
                    bars = self.ax.barh(bar_positions, series, height=width,
                                       label=series_names[i] if series_names and num_series > 1 else None,
                                       color=colors[i % len(colors)])
                    if show_values:
                        for bar in bars:
                            width_val = bar.get_width()
                            if width_val!= 0:
                                self.ax.text(width_val, bar.get_y() + bar.get_height()/2,
                                           f"{width_val:.2g}", ha='left', va='center', fontsize=8)
            self.ax.set_yticks(x)
            self.ax.set_yticklabels(labels)
            self.ax.set_ylabel(xlabel)
            self.ax.set_xlabel(ylabel)
            if num_series > 1:
                self.ax.legend()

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

def interactive_mode():
    """CLI loop for creating charts"""
    print("=" * 60)
    print(" BAR CHART MAKER - Interactive Mode")
    print("=" * 60)
    maker = BarChartMaker()

    while True:
        try:
            print("\nOptions: 1.Data string 2.CSV file 3.JSON file 4.Quit")
            choice = input("Choice: ").strip()

            if choice == '4' or choice.lower() in ['q', 'quit']:
                break

            labels, series_data, series_names = None, None, None
            title = "Bar Chart"

            if choice == '1':
                data_str = input("Enter data 'A:10,B:20,C:15': ").strip()
                labels, series_data = maker.parse_data_string(data_str)
                series_names = ["Value"]
                title = input("Chart title [Bar Chart]: ").strip() or "Bar Chart"

            elif choice == '2':
                filepath = input("CSV filepath: ").strip()
                labels, series_data, series_names = maker.load_csv(filepath)
                title = input("Chart title [Bar Chart]: ").strip() or "Bar Chart"

            elif choice == '3':
                filepath = input("JSON filepath: ").strip()
                labels, series_data, series_names = maker.load_json(filepath)
                title = input("Chart title [Bar Chart]: ").strip() or "Bar Chart"

            else:
                continue

            if not labels:
                continue

            # Options
            bar_type = input("Type [grouped/stacked, default=grouped]: ").strip().lower() or "grouped"
            orientation = input("Orientation [vertical/horizontal, default=vertical]: ").strip().lower() or "vertical"
            show_val = input("Show values on bars? [y/n, default=y]: ").strip().lower()
            show_values = show_val!= 'n'
            save = input("Save to file? Enter path or blank to display: ").strip()

            maker.plot(labels, series_data, series_names, title=title, bar_type=bar_type,
                      orientation=orientation, show_values=show_values, save_path=save or None)

        except KeyboardInterrupt:
            print("\nExiting...")
            break
        except Exception as e:
            print(f"Error: {e}")

def main():
    parser = argparse.ArgumentParser(
        description="Bar Chart Maker with Matplotlib",
        epilog="Example: python bar_chart.py --data 'A:10,B:20' --title Sales --save chart.png"
    )
    parser.add_argument("--data", help="Data string: 'A:10,B:20,C:15'")
    parser.add_argument("--csv", help="CSV file path")
    parser.add_argument("--json", help="JSON file path")
    parser.add_argument("--title", default="Bar Chart", help="Chart title")
    parser.add_argument("--xlabel", default="", help="X axis label")
    parser.add_argument("--ylabel", default="Value", help="Y axis label")
    parser.add_argument("--type", choices=['grouped', 'stacked'], default='grouped', help="Bar type")
    parser.add_argument("--orientation", choices=['vertical', 'horizontal'], default='vertical')
    parser.add_argument("--no-values", action="store_true", help="Hide values on bars")
    parser.add_argument("--no-grid", action="store_true", help="Hide grid")
    parser.add_argument("--save", help="Save to file path: chart.png/pdf/svg")
    parser.add_argument("-i", "--interactive", action="store_true", help="Interactive mode")
    args = parser.parse_args()

    maker = BarChartMaker()

    if args.interactive:
        interactive_mode()
        return

    labels, series_data, series_names = None, None, None

    if args.data:
        labels, series_data = maker.parse_data_string(args.data)
        series_names = ["Value"]
    elif args.csv:
        labels, series_data, series_names = maker.load_csv(args.csv)
    elif args.json:
        labels, series_data, series_names = maker.load_json(args.json)
    else:
        interactive_mode()
        return

    if labels and series_data:
        maker.plot(labels, series_data, series_names, title=args.title, xlabel=args.xlabel,
                  ylabel=args.ylabel, bar_type=args.type, orientation=args.orientation,
                  show_values=not args.no_values, grid=not args.no_grid, save_path=args.save)

if __name__ == "__main__":
    main()