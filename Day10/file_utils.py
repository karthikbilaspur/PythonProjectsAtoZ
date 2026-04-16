"""
Day 10 Program 5: CSV Reading + Dict Transformation + Statistics
Explanation: csv.DictReader gives each row as dict. We convert numeric strings to int/float.
filter_csv removes rows not matching criteria. summarize_csv computes aggregates.
Shows how stdlib modules replace manual parsing. Comprehensions transform data.
"""
import csv
from collections import defaultdict

def read_csv_to_dicts(filepath):
    # Read CSV into list of dicts. First row must be header.
    data = []
    try:
        with open(filepath, 'r', newline='') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Try to convert numeric strings to int/float
                cleaned = {}
                for k, v in row.items():
                    if v.isdigit():
                        cleaned[k] = int(v)
                    else:
                        try:
                            cleaned[k] = float(v)
                        except ValueError:
                            cleaned[k] = v
                data.append(cleaned)
        return data
    except FileNotFoundError:
        print(f"Error: {filepath} not found")
        return []

def filter_csv(data, **criteria):
    # Keep rows where all criteria match. Example: filter_csv(data, age=25, city="Bangalore")
    return [row for row in data if all(row.get(k) == v for k, v in criteria.items())]

def summarize_csv(data, group_by, agg_col):
    # Group by column, sum agg_col. Example: total sales by city
    groups = defaultdict(float)
    for row in data:
        key = row.get(group_by)
        val = row.get(agg_col, 0)
        if isinstance(val, (int, float)):
            groups[key] += val
    return dict(groups)

def write_dicts_to_csv(data, filepath):
    if not data:
        return
    headers = data[0].keys()
    with open(filepath, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(data)

if __name__ == "__main__":
    # Demo with fake data if no file
    sample = [
        {"name": "Arjun", "city": "Bangalore", "sales": 50000},
        {"name": "Neha", "city": "Mumbai", "sales": 75000},
        {"name": "Riya", "city": "Bangalore", "sales": 60000}
    ]
    print("Total sales by city:", summarize_csv(sample, "city", "sales"))