import json
import os
import sys
from datetime import datetime
from collections import Counter, defaultdict
from pathlib import Path

HISTORY_FILE = "json_parser_history.json"

class JSONParser:
    """Full featured JSON parser with validation, query, edit, and stats"""

    def __init__(self):
        self.history = self.load_history()
        self.current_data = None
        self.current_file = None
        self.current_path = [] # For navigation like ['users', 0, 'name']

    def load_history(self):
        """Load operation history"""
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
        """Record operation"""
        entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            **data
        }
        self.history.append(entry)
        self.save_history()

    def display_menu(self):
        """Main menu"""
        file_info = f"Loaded: {os.path.basename(self.current_file)}" if self.current_file else "No file loaded"
        size_info = ""
        if self.current_data is not None:
            if isinstance(self.current_data, dict):
                size_info = f"Dict with {len(self.current_data)} keys"
            elif isinstance(self.current_data, list):
                size_info = f"List with {len(self.current_data)} items"
            else:
                size_info = f"Type: {type(self.current_data).__name__}"

        print("\n" + "="*60)
        print(" JSON PARSER")
        print("="*60)
        print(f"{file_info} | {size_info}")
        print("-" * 60)
        print("1. Load JSON File")
        print("2. Load JSON from Text")
        print("3. Validate JSON")
        print("4. Pretty Print")
        print("5. Minify JSON")
        print("6. View Structure Tree")
        print("7. Query by Path: data.users[0].name")
        print("8. Search All Values")
        print("9. Flatten JSON: dot notation")
        print("10. Find All Keys")
        print("11. Edit Value by Path")
        print("12. Add/Delete Key")
        print("13. Compare Two JSON Files")
        print("14. JSON Stats: Size, Depth, Types")
        print("15. Export Formatted")
        print("16. View History")
        print("17. Quit")
        print("="*60)

    def get_file_path(self, prompt="Enter path to.json file: "):
        """Get and validate JSON file path"""
        while True:
            path = input(prompt).strip().strip('"')
            if not path:
                return None
            if not os.path.exists(path):
                print(f"File not found: {path}")
                retry = input("Try again? y/n: ").lower()
                if retry!= 'y':
                    return None
                continue
            return os.path.abspath(path)

    def get_input(self, prompt, allow_empty=False):
        """Get user input"""
        while True:
            value = input(prompt).strip()
            if value or allow_empty:
                return value
            print("Input cannot be empty.")

    # ---------------- Feature 1-2: Load JSON ----------------
    def load_json_file(self):
        """Load and parse JSON file"""
        print("\n--- Load JSON File ---")
        filepath = self.get_file_path()
        if not filepath:
            return

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()

            # Try to parse
            data = json.loads(content)
            self.current_data = data
            self.current_file = filepath
            self.current_path = []

            print(f"\nLoaded successfully!")
            print(f"File: {os.path.basename(filepath)}")
            print(f"Size: {len(content):,} bytes")
            print(f"Type: {type(data).__name__}")
            if isinstance(data, dict):
                print(f"Top-level keys: {len(data)}")
            elif isinstance(data, list):
                print(f"Items: {len(data)}")

            self.add_to_history({
                "mode": "Load File",
                "file": os.path.basename(filepath),
                "size": len(content),
                "type": type(data).__name__
            })

        except json.JSONDecodeError as e:
            print(f"\nJSON Parse Error:")
            print(f"Line {e.lineno}, Column {e.colno}: {e.msg}")
            # Show context
            lines = content.split('\n')
            start = max(0, e.lineno - 3)
            end = min(len(lines), e.lineno + 2)
            print("\nContext:")
            for i in range(start, end):
                marker = " -> " if i == e.lineno - 1 else " "
                print(f"{marker}{i+1:4}: {lines[i]}")
        except Exception as e:
            print(f"Error loading file: {e}")

    def load_json_text(self):
        """Load JSON from pasted text"""
        print("\n--- Load JSON from Text ---")
        print("Paste JSON and type 'END' on new line when done")
        lines = []
        while True:
            line = input()
            if line.strip().upper() == "END":
                break
            lines.append(line)

        content = "\n".join(lines)
        if not content.strip():
            print("No JSON entered.")
            return

        try:
            data = json.loads(content)
            self.current_data = data
            self.current_file = "pasted_json"
            self.current_path = []

            print(f"\nParsed successfully!")
            print(f"Type: {type(data).__name__}")
            if isinstance(data, dict):
                print(f"Top-level keys: {len(data)}")
            elif isinstance(data, list):
                print(f"Items: {len(data)}")

            self.add_to_history({
                "mode": "Load Text",
                "size": len(content),
                "type": type(data).__name__
            })

        except json.JSONDecodeError as e:
            print(f"\nJSON Parse Error:")
            print(f"Line {e.lineno}, Column {e.colno}: {e.msg}")

    # ---------------- Feature 3-5: Validate/Format ----------------
    def validate_json(self):
        """Validate current JSON or input"""
        print("\n--- Validate JSON ---")
        if self.current_data is None:
            print("No JSON loaded. Load file or text first.")
            text = self.get_input("Or paste JSON to validate: ", allow_empty=True)
            if not text:
                return
            try:
                json.loads(text)
                print("\n✓ Valid JSON!")
            except json.JSONDecodeError as e:
                print(f"\n✗ Invalid JSON:")
                print(f"Line {e.lineno}, Column {e.colno}: {e.msg}")
        else:
            print(f"\n✓ Current JSON is valid!")
            print(f"File: {os.path.basename(self.current_file) if self.current_file else 'Pasted'}")

    def pretty_print(self):
        """Pretty print with indentation"""
        if self.current_data is None:
            print("\nNo JSON loaded. Use option 1 or 2 first.")
            return

        indent = self.get_int("Indentation spaces 2-8: ", 2, 8)
        sort = self.get_yes_no("Sort keys alphabetically?")

        print("\n" + "="*60)
        print(" PRETTY PRINTED JSON")
        print("="*60)
        print(json.dumps(self.current_data, indent=indent, sort_keys=sort, ensure_ascii=False))
        print("="*60)

    def minify_json(self):
        """Minify JSON - remove whitespace"""
        if self.current_data is None:
            print("\nNo JSON loaded. Use option 1 or 2 first.")
            return

        minified = json.dumps(self.current_data, separators=(',', ':'), ensure_ascii=False)

        print("\n" + "="*60)
        print(" MINIFIED JSON")
        print("="*60)
        print(minified)
        print("="*60)
        print(f"\nOriginal size: {len(json.dumps(self.current_data)):,} bytes")
        print(f"Minified size: {len(minified):,} bytes")
        print(f"Saved: {len(json.dumps(self.current_data)) - len(minified):,} bytes")

        save = self.get_yes_no("Save minified to file?")
        if save:
            filename = f"minified_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(minified)
            print(f"Saved to: {filename}")

    # ---------------- Feature 6: Tree View ----------------
    def build_tree(self, data, max_depth=5, current_depth=0, prefix=""):
        """Build tree representation"""
        lines = []
        if current_depth >= max_depth:
            lines.append(prefix + "...")
            return lines

        if isinstance(data, dict):
            for i, (key, value) in enumerate(data.items()):
                is_last = i == len(data) - 1
                connector = "└── " if is_last else "├── "
                lines.append(f"{prefix}{connector}{key}: {self.get_type_str(value)}")

                if isinstance(value, (dict, list)) and value:
                    extension = " " if is_last else "│ "
                    lines.extend(self.build_tree(value, max_depth, current_depth + 1, prefix + extension))

        elif isinstance(data, list):
            for i, item in enumerate(data[:10]): # Limit to 10 items
                is_last = i == min(len(data), 10) - 1
                connector = "└── " if is_last else "├── "
                lines.append(f"{prefix}{connector}[{i}]: {self.get_type_str(item)}")

                if isinstance(item, (dict, list)) and item:
                    extension = " " if is_last else "│ "
                    lines.extend(self.build_tree(item, max_depth, current_depth + 1, prefix + extension))

            if len(data) > 10:
                lines.append(f"{prefix}└──... ({len(data) - 10} more items)")

        return lines

    def get_type_str(self, value):
        """Get short type description"""
        if isinstance(value, dict):
            return f"{{dict}} {len(value)} keys"
        elif isinstance(value, list):
            return f"[list] {len(value)} items"
        elif isinstance(value, str):
            preview = value[:30] + "..." if len(value) > 30 else value
            return f'"{preview}"'
        elif value is None:
            return "null"
        else:
            return str(value)

    def view_structure_tree(self):
        """Display JSON structure as tree"""
        if self.current_data is None:
            print("\nNo JSON loaded. Use option 1 or 2 first.")
            return

        depth = self.get_int("Max depth to show 1-10: ", 1, 10)

        print("\n" + "="*60)
        print(" JSON STRUCTURE TREE")
        print("="*60)
        print("root")
        lines = self.build_tree(self.current_data, max_depth=depth)
        for line in lines:
            print(line)
        print("="*60)

    # ---------------- Feature 7: Query by Path ----------------
    def parse_path(self, path_str):
        """Parse path like 'users[0].name' into list"""
        path = []
        current = ""
        in_bracket = False

        for char in path_str:
            if char == '.':
                if current:
                    path.append(current)
                    current = ""
            elif char == '[':
                if current:
                    path.append(current)
                    current = ""
                in_bracket = True
            elif char == ']':
                if current:
                    # Try to convert to int for array index
                    try:
                        path.append(int(current))
                    except ValueError:
                        path.append(current)
                    current = ""
                in_bracket = False
            else:
                current += char

        if current:
            path.append(current)

        return path

    def get_by_path(self, data, path):
        """Get value by path list"""
        current = data
        for key in path:
            try:
                if isinstance(current, list):
                    current = current[key]
                elif isinstance(current, dict):
                    current = current[key]
                else:
                    return None, f"Cannot access '{key}' on {type(current).__name__}"
            except (KeyError, IndexError, TypeError) as e:
                return None, f"Path not found: {key}"
        return current, None

    def query_by_path(self):
        """Query JSON using path notation"""
        if self.current_data is None:
            print("\nNo JSON loaded. Use option 1 or 2 first.")
            return

        print("\n--- Query by Path ---")
        print("Examples: users[0].name, data.items, settings.theme")
        path_str = self.get_input("Enter path: ")

        path = self.parse_path(path_str)
        value, error = self.get_by_path(self.current_data, path)

        print("\n" + "-"*60)
        print(f"Path: {path_str}")
        if error:
            print(f"Error: {error}")
        else:
            print(f"Type: {type(value).__name__}")
            print(f"Value:")
            if isinstance(value, (dict, list)):
                print(json.dumps(value, indent=2, ensure_ascii=False))
            else:
                print(value)
        print("-" * 60)

    # ---------------- Feature 8: Search ----------------
    def search_all_values(self):
        """Search all values in JSON"""
        if self.current_data is None:
            print("\nNo JSON loaded. Use option 1 or 2 first.")
            return

        print("\n--- Search All Values ---")
        keyword = self.get_input("Search keyword: ").lower()
        if not keyword:
            return

        results = []

        def search_recursive(data, path):
            if isinstance(data, dict):
                for k, v in data.items():
                    new_path = path + [k]
                    if keyword in str(k).lower():
                        results.append(("key", new_path, k))
                    search_recursive(v, new_path)
            elif isinstance(data, list):
                for i, item in enumerate(data):
                    new_path = path + [i]
                    search_recursive(item, new_path)
            else:
                if keyword in str(data).lower():
                    results.append(("value", path, data))

        search_recursive(self.current_data, [])

        if not results:
            print(f"No results found for '{keyword}'")
            return

        print(f"\n--- Found {len(results)} Results ---")
        print("-" * 70)
        for match_type, path, value in results[:50]: # Limit to 50
            path_str = '.'.join(str(p) for p in path)
            val_str = str(value)[:50]
            if len(str(value)) > 50:
                val_str += "..."
            print(f"[{match_type}] {path_str} = {val_str}")

        if len(results) > 50:
            print(f"... and {len(results) - 50} more")
        print("-" * 70)

    # ---------------- Feature 9: Flatten ----------------
    def flatten_json(self, data, parent_key='', sep='.'):
        """Flatten nested JSON to dot notation"""
        items = []
        if isinstance(data, dict):
            for k, v in data.items():
                new_key = f"{parent_key}{sep}{k}" if parent_key else k
                if isinstance(v, (dict, list)):
                    items.extend(self.flatten_json(v, new_key, sep=sep).items())
                else:
                    items.append((new_key, v))
        elif isinstance(data, list):
            for i, v in enumerate(data):
                new_key = f"{parent_key}{sep}{i}" if parent_key else str(i)
                if isinstance(v, (dict, list)):
                    items.extend(self.flatten_json(v, new_key, sep=sep).items())
                else:
                    items.append((new_key, v))
        else:
            items.append((parent_key, data))
        return dict(items)

    def flatten_feature(self):
        """Flatten JSON feature"""
        if self.current_data is None:
            print("\nNo JSON loaded. Use option 1 or 2 first.")
            return

        print("\n--- Flatten JSON ---")
        sep = self.get_input("Separator (default.): ", allow_empty=True) or '.'

        flattened = self.flatten_json(self.current_data, sep=sep)

        print(f"\n--- Flattened JSON ({len(flattened)} keys) ---")
        print("-" * 70)
        for key, value in list(flattened.items())[:30]:
            val_str = str(value)[:40]
            if len(str(value)) > 40:
                val_str += "..."
            print(f"{key:<40} = {val_str}")

        if len(flattened) > 30:
            print(f"... and {len(flattened) - 30} more")

        print("-" * 70)

        save = self.get_yes_no("Save flattened to file?")
        if save:
            filename = f"flattened_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(flattened, f, indent=2, ensure_ascii=False)
            print(f"Saved to: {filename}")

    # ---------------- Feature 10: Find All Keys ----------------
    def find_all_keys(self):
        """List all unique keys in JSON"""
        if self.current_data is None:
            print("\nNo JSON loaded. Use option 1 or 2 first.")
            return

        keys = set()

        def collect_keys(data):
            if isinstance(data, dict):
                for k, v in data.items():
                    keys.add(k)
                    collect_keys(v)
            elif isinstance(data, list):
                for item in data:
                    collect_keys(item)

        collect_keys(self.current_data)

        print(f"\n--- All Keys ({len(keys)}) ---")
        print("-" * 40)
        for key in sorted(keys):
            print(f" {key}")
        print("-" * 40)

    # ---------------- Feature 11-12: Edit ----------------
    def edit_value_by_path(self):
        """Edit value at specific path"""
        if self.current_data is None:
            print("\nNo JSON loaded. Use option 1 or 2 first.")
            return

        print("\n--- Edit Value by Path ---")
        path_str = self.get_input("Enter path e.g. users[0].name: ")
        path = self.parse_path(path_str)

        # Navigate to parent
        current = self.current_data
        for key in path[:-1]:
            try:
                current = current[key]
            except (KeyError, IndexError, TypeError):
                print(f"Path not found: {key}")
                return

        last_key = path[-1]
        try:
            old_value = current[last_key]
            print(f"\nCurrent value: {old_value}")
            print(f"Type: {type(old_value).__name__}")

            new_value_str = self.get_input("New value: ")

            # Try to preserve type
            if isinstance(old_value, bool):
                new_value = new_value_str.lower() in ['true', 'yes', '1']
            elif isinstance(old_value, int):
                new_value = int(new_value_str)
            elif isinstance(old_value, float):
                new_value = float(new_value_str)
            elif old_value is None:
                new_value = None if new_value_str.lower() == 'null' else new_value_str
            else:
                new_value = new_value_str

            current[last_key] = new_value
            print(f"Updated: {old_value} -> {new_value}")

            save = self.get_yes_no("Save changes to file?")
            if save and self.current_file and self.current_file!= "pasted_json":
                with open(self.current_file, 'w', encoding='utf-8') as f:
                    json.dump(self.current_data, f, indent=2, ensure_ascii=False)
                print(f"Saved to: {self.current_file}")
            elif save:
                filename = f"edited_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(self.current_data, f, indent=2, ensure_ascii=False)
                print(f"Saved to: {filename}")

        except (KeyError, IndexError, TypeError) as e:
            print(f"Error accessing path: {e}")
        except ValueError as e:
            print(f"Invalid value type: {e}")

    def add_delete_key(self):
        """Add or delete key"""
        if self.current_data is None:
            print("\nNo JSON loaded. Use option 1 or 2 first.")
            return

        print("\n--- Add/Delete Key ---")
        print("1. Add key 2. Delete key")
        choice = input("Pick 1-2: ").strip()

        if choice == "1":
            path_str = self.get_input("Parent path (empty for root): ", allow_empty=True)
            key = self.get_input("New key name: ")
            value_str = self.get_input("Value (JSON format): ")

            try:
                value = json.loads(value_str)
            except json.JSONDecodeError:
                value = value_str # Treat as string

            if not path_str:
                target = self.current_data
            else:
                path = self.parse_path(path_str)
                target, error = self.get_by_path(self.current_data, path)
                if error:
                    print(f"Error: {error}")
                    return

            if isinstance(target, dict):
                target[key] = value
                print(f"Added: {key} = {value}")
            else:
                print("Cannot add key to non-dict")

        elif choice == "2":
            path_str = self.get_input("Path to key e.g. user.email: ")
            path = self.parse_path(path_str)

            if len(path) < 1:
                print("Invalid path")
                return

            # Navigate to parent
            current = self.current_data
            for key in path[:-1]:
                try:
                    current = current[key]
                except (KeyError, IndexError, TypeError):
                    print(f"Path not found")
                    return

            last_key = path[-1]
            if isinstance(current, dict) and last_key in current:
                del current[last_key]
                print(f"Deleted: {last_key}")
            else:
                print("Key not found or cannot delete")

        else:
            print("Invalid choice")
            return

        save = self.get_yes_no("Save changes?")
        if save and self.current_file and self.current_file!= "pasted_json":
            with open(self.current_file, 'w', encoding='utf-8') as f:
                json.dump(self.current_data, f, indent=2, ensure_ascii=False)
            print("Saved.")

    # ---------------- Feature 13: Compare ----------------
    def compare_json(self):
        """Compare two JSON files"""
        print("\n--- Compare Two JSON Files ---")
        file1 = self.get_file_path("First file: ")
        if not file1:
            return
        file2 = self.get_file_path("Second file: ")
        if not file2:
            return

        try:
            with open(file1, 'r', encoding='utf-8') as f:
                data1 = json.load(f)
            with open(file2, 'r', encoding='utf-8') as f:
                data2 = json.load(f)

            # Flatten both for comparison
            flat1 = self.flatten_json(data1)
            flat2 = self.flatten_json(data2)

            keys1 = set(flat1.keys())
            keys2 = set(flat2.keys())

            only_in_1 = keys1 - keys2
            only_in_2 = keys2 - keys1
            common = keys1 & keys2

            diff_values = []
            for key in common:
                if flat1[key]!= flat2[key]:
                    diff_values.append((key, flat1[key], flat2[key]))

            print(f"\n--- Comparison Results ---")
            print(f"File 1: {os.path.basename(file1)}")
            print(f"File 2: {os.path.basename(file2)}")
            print("-" * 60)
            print(f"Keys only in File 1: {len(only_in_1)}")
            if only_in_1:
                for k in list(only_in_1)[:5]:
                    print(f" + {k}")
            print(f"\nKeys only in File 2: {len(only_in_2)}")
            if only_in_2:
                for k in list(only_in_2)[:5]:
                    print(f" + {k}")
            print(f"\nDifferent values: {len(diff_values)}")
            for key, v1, v2 in diff_values[:10]:
                print(f" {key}:")
                print(f" File1: {str(v1)[:40]}")
                print(f" File2: {str(v2)[:40]}")
            if len(diff_values) > 10:
                print(f"... and {len(diff_values) - 10} more differences")
            print("-" * 60)

        except Exception as e:
            print(f"Error comparing: {e}")

    # ---------------- Feature 14: Stats ----------------
    def calculate_depth(self, data, current_depth=0):
        """Calculate max depth of JSON"""
        if isinstance(data, dict):
            if not data:
                return current_depth
            return max(self.calculate_depth(v, current_depth + 1) for v in data.values())
        elif isinstance(data, list):
            if not data:
                return current_depth
            return max(self.calculate_depth(item, current_depth + 1) for item in data)
        else:
            return current_depth

    def count_nodes(self, data):
        """Count total nodes in JSON"""
        count = 1
        if isinstance(data, dict):
            for v in data.values():
                count += self.count_nodes(v)
        elif isinstance(data, list):
            for item in data:
                count += self.count_nodes(item)
        return count

    def json_stats(self):
        """Show detailed JSON statistics"""
        if self.current_data is None:
            print("\nNo JSON loaded. Use option 1 or 2 first.")
            return

        data_str = json.dumps(self.current_data)
        size_bytes = len(data_str.encode('utf-8'))

        print("\n" + "="*60)
        print(" JSON STATISTICS")
        print("="*60)
        print(f"File: {os.path.basename(self.current_file) if self.current_file else 'Pasted'}")
        print(f"Size: {size_bytes:,} bytes ({size_bytes/1024:.1f} KB)")
        print(f"Type: {type(self.current_data).__name__}")

        if isinstance(self.current_data, dict):
            print(f"Top-level Keys: {len(self.current_data)}")
        elif isinstance(self.current_data, list):
            print(f"Items: {len(self.current_data)}")

        depth = self.calculate_depth(self.current_data)
        nodes = self.count_nodes(self.current_data)

        print(f"Max Depth: {depth} levels")
        print(f"Total Nodes: {nodes:,}")

        # Type distribution
        type_counter = Counter()

        def count_types(data):
            type_counter[type(data).__name__] += 1
            if isinstance(data, dict):
                for v in data.values():
                    count_types(v)
            elif isinstance(data, list):
                for item in data:
                    count_types(item)

        count_types(self.current_data)

        print(f"\nType Distribution:")
        for t, count in type_counter.most_common():
            print(f" {t:<10} {count:>8}")

        print("="*60)

    # ---------------- Feature 15: Export ----------------
    def export_formatted(self):
        """Export with custom formatting"""
        if self.current_data is None:
            print("\nNo JSON loaded. Use option 1 or 2 first.")
            return

        print("\n--- Export Formatted ---")
        indent = self.get_int("Indentation spaces 0-8 (0=minify): ", 0, 8)
        sort = self.get_yes_no("Sort keys?")

        filename = f"export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        try:
            with open(filename, 'w', encoding='utf-8') as f:
                if indent == 0:
                    json.dump(self.current_data, f, separators=(',', ':'), sort_keys=sort, ensure_ascii=False)
                else:
                    json.dump(self.current_data, f, indent=indent, sort_keys=sort, ensure_ascii=False)
            print(f"\nExported to: {filename}")
        except Exception as e:
            print(f"Error exporting: {e}")

    def view_history(self):
        """Show operation history"""
        if not self.history:
            print("\nNo history yet.")
            return

        print(f"\n--- Operation History (Last {len(self.history)}) ---")
        print("-" * 70)
        for i, entry in enumerate(reversed(self.history), 1):
            print(f"{i}. [{entry['timestamp']}] {entry['mode']}")
            if 'file' in entry:
                print(f" File: {entry['file']}")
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

    def get_yes_no(self, prompt):
        """Helper for yes/no"""
        while True:
            ans = input(prompt + " y/n: ").strip().lower()
            if ans in ['y', 'yes']:
                return True
            elif ans in ['n', 'no']:
                return False
            print("Please enter y or n")

    def run(self):
        """Main program loop"""
        print("Welcome to JSON Parser!")
        print("Load, validate, query, edit, and analyze JSON files.")

        while True:
            self.display_menu()
            choice = input("Choose 1-17: ").strip()

            if choice == "1":
                self.load_json_file()
            elif choice == "2":
                self.load_json_text()
            elif choice == "3":
                self.validate_json()
            elif choice == "4":
                self.pretty_print()
            elif choice == "5":
                self.minify_json()
            elif choice == "6":
                self.view_structure_tree()
            elif choice == "7":
                self.query_by_path()
            elif choice == "8":
                self.search_all_values()
            elif choice == "9":
                self.flatten_feature()
            elif choice == "10":
                self.find_all_keys()
            elif choice == "11":
                self.edit_value_by_path()
            elif choice == "12":
                self.add_delete_key()
            elif choice == "13":
                self.compare_json()
            elif choice == "14":
                self.json_stats()
            elif choice == "15":
                self.export_formatted()
            elif choice == "16":
                self.view_history()
            elif choice == "17":
                print("\nHistory saved. Goodbye!")
                break
            else:
                print("Please pick 1-17.")

            input("\nPress Enter to continue...")

if __name__ == "__main__":
    app = JSONParser()
    app.run()