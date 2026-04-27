#!/usr/bin/env python3
"""
Unit Converter
Converts between length, weight, and volume units.
Usage: python unit_converter.py
       python unit_converter.py 10 km to mi
       python unit_converter.py --file batch.csv
"""

import argparse
import csv
import sys

# === UNIT DEFINITIONS ===
# All units defined relative to base: meter, kilogram, liter

LENGTH_UNITS = {
    # Metric
    "km": 1000, "kilometer": 1000, "kilometre": 1000,
    "m": 1, "meter": 1, "metre": 1,
    "cm": 0.01, "centimeter": 0.01, "centimetre": 0.01,
    "mm": 0.001, "millimeter": 0.001, "millimetre": 0.001,
    "um": 1e-6, "micrometer": 1e-6, "micron": 1e-6,
    "nm": 1e-9, "nanometer": 1e-9,
    # Imperial/US
    "mi": 1609.344, "mile": 1609.344, "miles": 1609.344,
    "yd": 0.9144, "yard": 0.9144, "yards": 0.9144,
    "ft": 0.3048, "foot": 0.3048, "feet": 0.3048,
    "in": 0.0254, "inch": 0.0254, "inches": 0.0254,
    "nmi": 1852, "nautical_mile": 1852,
    # Others
    "lightyear": 9.4607e15, "ly": 9.4607e15,
    "au": 1.495978707e11, "astronomical_unit": 1.495978707e11,
}

WEIGHT_UNITS = {
    # Metric
    "kg": 1, "kilogram": 1, "kilo": 1,
    "g": 0.001, "gram": 0.001,
    "mg": 1e-6, "milligram": 1e-6,
    "ug": 1e-9, "microgram": 1e-9,
    "t": 1000, "tonne": 1000, "metric_ton": 1000,
    # Imperial/US
    "lb": 0.45359237, "lbs": 0.45359237, "pound": 0.45359237, "pounds": 0.45359237,
    "oz": 0.028349523125, "ounce": 0.028349523125, "ounces": 0.028349523125,
    "st": 6.35029318, "stone": 6.35029318,
    "ton": 907.18474, "short_ton": 907.18474, "us_ton": 907.18474,
    "long_ton": 1016.0469088, "uk_ton": 1016.0469088,
    "grain": 6.479891e-5,
}

VOLUME_UNITS = {
    # Metric
    "l": 1, "liter": 1, "litre": 1, "liters": 1, "litres": 1,
    "ml": 0.001, "milliliter": 0.001, "millilitre": 0.001,
    "cl": 0.01, "centiliter": 0.01,
    "dl": 0.1, "deciliter": 0.1,
    "m3": 1000, "cubic_meter": 1000, "cubic_metre": 1000,
    "cm3": 0.001, "cubic_centimeter": 0.001, "cc": 0.001,
    # US
    "gal": 3.785411784, "gallon": 3.785411784, "us_gallon": 3.785411784,
    "qt": 0.946352946, "quart": 0.946352946, "us_quart": 0.946352946,
    "pt": 0.473176473, "pint": 0.473176473, "us_pint": 0.473176473,
    "cup": 0.2365882365, "cups": 0.2365882365, "us_cup": 0.2365882365,
    "floz": 0.0295735295625, "fl_oz": 0.0295735295625, "fluid_ounce": 0.0295735295625,
    "tbsp": 0.01478676478125, "tablespoon": 0.01478676478125,
    "tsp": 0.00492892159375, "teaspoon": 0.00492892159375,
    # UK Imperial
    "uk_gal": 4.54609, "uk_gallon": 4.54609, "imperial_gallon": 4.54609,
    "uk_qt": 1.1365225, "uk_quart": 1.1365225,
    "uk_pt": 0.56826125, "uk_pint": 0.56826125,
    "uk_floz": 0.0284130625, "uk_fluid_ounce": 0.0284130625,
}

ALL_CATEGORIES = {
    "length": LENGTH_UNITS,
    "weight": WEIGHT_UNITS,
    "volume": VOLUME_UNITS,
}

# === END UNITS ===

def normalize_unit(unit_str):
    """Clean and lowercase unit string"""
    return unit_str.lower().strip().replace(" ", "_")

def find_category(unit):
    """Find which category a unit belongs to"""
    unit = normalize_unit(unit)
    for cat_name, units in ALL_CATEGORIES.items():
        if unit in units:
            return cat_name, units[unit]
    return None, None

def convert(value, from_unit, to_unit):
    """Convert value from one unit to another"""
    from_unit = normalize_unit(from_unit)
    to_unit = normalize_unit(to_unit)

    from_cat, from_factor = find_category(from_unit)
    to_cat, to_factor = find_category(to_unit)

    if not from_cat:
        return None, f"Unknown unit: {from_unit}"
    if not to_cat:
        return None, f"Unknown unit: {to_unit}"
    if from_cat!= to_cat:
        return None, f"Cannot convert {from_cat} to {to_cat}"

    # Convert to base, then to target
    base_value = value * from_factor
    result = base_value / to_factor
    return result, None

def format_result(value):
    """Format number nicely: 1000 -> 1,000, 0.0001 -> 1e-4, 1.333333 -> 1.333333"""
    if value == 0:
        return "0"
    if abs(value) >= 1000 or abs(value) < 0.001:
        return f"{value:.6g}" # scientific if needed
    if value == int(value):
        return f"{int(value):,}" # add commas
    return f"{value:.6f}".rstrip("0").rstrip(".") # trim trailing zeros

def list_units(category=None):
    """Print all units in category or all categories"""
    if category:
        category = category.lower()
        if category not in ALL_CATEGORIES:
            print(f"Unknown category: {category}. Choose: length, weight, volume")
            return
        units = ALL_CATEGORIES[category]
        print(f"\n{category.upper()} UNITS:")
        print("-" * 40)
        # Group aliases
        seen_factors = {}
        for unit, factor in sorted(units.items()):
            if factor not in seen_factors:
                seen_factors[factor] = []
            seen_factors[factor].append(unit)
        for factor, aliases in sorted(seen_factors.items(), key=lambda x: x[0], reverse=True):
            print(f"{', '.join(aliases[:3]):<30} = {factor} base")
    else:
        for cat in ALL_CATEGORIES:
            list_units(cat)

def interactive_mode():
    """CLI loop for conversions"""
    print("=" * 60)
    print(" UNIT CONVERTER - Length, Weight, Volume")
    print("=" * 60)
    print("Examples: 10 km to mi | 5 cups to ml | 180 lbs to kg")
    print("Commands: list, list length, quit")
    print("-" * 60)

    while True:
        try:
            user_input = input("\n> ").strip()
            if not user_input:
                continue
            if user_input.lower() in ["q", "quit", "exit"]:
                break
            if user_input.lower() == "list":
                list_units()
                continue
            if user_input.lower().startswith("list "):
                cat = user_input.split()[1]
                list_units(cat)
                continue

            # Parse: "10 km to mi" or "10 km mi"
            parts = user_input.split()
            if "to" in parts:
                to_idx = parts.index("to")
                value = float(parts[0])
                from_unit = parts[1]
                to_unit = parts[to_idx + 1]
            elif len(parts) == 3:
                value = float(parts[0])
                from_unit = parts[1]
                to_unit = parts[2]
            else:
                print("Format: VALUE FROM_UNIT to TO_UNIT | Example: 10 km to mi")
                continue

            result, error = convert(value, from_unit, to_unit)
            if error:
                print(f"Error: {error}")
            else:
                print(f"\n{value} {from_unit} = {format_result(result)} {to_unit}")

        except ValueError:
            print("Error: Invalid number")
        except KeyboardInterrupt:
            print("\nExiting...")
            break
        except Exception as e:
            print(f"Error: {e}")

def batch_convert(filepath):
    """Read CSV: value,from_unit,to_unit and output results"""
    if not filepath.endswith(".csv"):
        print("Batch file must be.csv")
        return

    results = []
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            header = next(reader, None) # skip header if present
            for i, row in enumerate(reader, 2):
                if len(row) < 3:
                    results.append([i, "Invalid row", "", ""])
                    continue
                try:
                    value = float(row[0])
                    from_unit = row[1]
                    to_unit = row[2]
                    result, error = convert(value, from_unit, to_unit)
                    if error:
                        results.append([i, error, "", ""])
                    else:
                        results.append([i, f"{value} {from_unit}", f"{format_result(result)} {to_unit}", "OK"])
                except ValueError:
                    results.append([i, "Invalid number", "", ""])

        # Print results
        print(f"\nBatch Conversion Results from {filepath}")
        print(f"{'Line':<6} {'Input':<20} {'Result':<25} {'Status'}")
        print("-" * 70)
        for r in results:
            print(f"{r[0]:<6} {r[1]:<20} {r[2]:<25} {r[3]}")

        # Save output
        out_file = filepath.replace(".csv", "_converted.csv")
        with open(out_file, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Line", "Input", "Result", "Status"])
            writer.writerows(results)
        print(f"\nSaved to {out_file}")

    except FileNotFoundError:
        print(f"File not found: {filepath}")
    except Exception as e:
        print(f"Error: {e}")

def main():
    parser = argparse.ArgumentParser(
        description="Unit Converter for Length, Weight, Volume",
        epilog="Example: python unit_converter.py 10 km to mi"
    )
    parser.add_argument("args", nargs="*", help="VALUE FROM_UNIT to TO_UNIT")
    parser.add_argument("--file", help="Batch convert CSV: value,from_unit,to_unit")
    parser.add_argument("--list", nargs="?", const="all", help="List units: length, weight, volume, or all")
    args = parser.parse_args()

    if args.list:
        if args.list == "all":
            list_units()
        else:
            list_units(args.list)
        return

    if args.file:
        batch_convert(args.file)
        return

    if args.args:
        # Command line mode: python unit_converter.py 10 km to mi
        parts = args.args
        if "to" in parts:
            to_idx = parts.index("to")
            try:
                value = float(parts[0])
                from_unit = parts[1]
                to_unit = parts[to_idx + 1]
                result, error = convert(value, from_unit, to_unit)
                if error:
                    print(f"Error: {error}")
                else:
                    print(f"{value} {from_unit} = {format_result(result)} {to_unit}")
            except ValueError:
                print("Error: Invalid number")
        else:
            print("Format: VALUE FROM_UNIT to TO_UNIT")
    else:
        # Interactive mode
        interactive_mode()

if __name__ == "__main__":
    main()