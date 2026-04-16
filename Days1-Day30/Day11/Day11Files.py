
```python
#!/usr/bin/env python3
"""
Day 11: File & OS Superpowers
10 stdlib programs in one CLI.
Usage: python Day11Files.py --help
Modules: pathlib, os, shutil, glob, tempfile
"""
import argparse
import shutil
import tempfile
from pathlib import Path

def cmd_inspect(args):
    path = args.path
    print(f"Absolute: {path.resolve()}")
    print(f"Parent: {path.parent}")
    print(f"Name: {path.name}")
    print(f"Suffix: {path.suffix}")
    print(f"Exists: {path.exists()}")
    print(f"Is Dir: {path.is_dir()}")
    print(f"Is File: {path.is_file()}")
    if path.is_file():
        size_kb = path.stat().st_size / 1024
        print(f"Size: {size_kb:.2f} KB")
    if path.is_dir():
        items = sum(1 for _ in path.iterdir())
        print(f"Items: {items}")

def cmd_rename(args):
    folder, prefix, ext = args.folder, args.prefix, args.ext
    count = 0
    for file in folder.glob(f"*{ext}"):
        new_name = file.with_name(f"{prefix}{file.name}")
        file.rename(new_name)
        print(f"Renamed {file.name} -> {new_name.name}")
        count += 1
    print(f"Total renamed: {count}")

def cmd_tree(args):
    def _tree(root: Path, level=0):
        indent = "  " * level
        print(f"{indent}{root.name}/")
        try:
            for path in sorted(root.iterdir()):
                if path.is_dir():
                    _tree(path, level + 1)
                else:
                    print(f"{indent}  {path.name}")
        except PermissionError:
            print(f"{indent}  [Permission Denied]")
    _tree(args.folder)

def cmd_copy(args):
    src, dst, force = args.src, args.dst, args.force
    if dst.exists() and not force:
        print(f"Error: {dst} exists. Use --force to overwrite.")
        return
    shutil.copy2(src, dst)
    print(f"Copied {src} -> {dst}")

def cmd_zip(args):
    folder, output = args.folder, args.output
    archive_path = shutil.make_archive(output, 'zip', folder)
    print(f"Created archive: {archive_path}")

def cmd_du(args):
    folder = args.folder
    for sub in folder.iterdir():
        if sub.is_dir():
            size = sum(f.stat().st_size for f in sub.rglob('*') if f.is_file())
            print(f"{sub.name}: {size / 1_048_576:.2f} MB")

def cmd_large(args):
    folder, min_mb = args.folder, args.min
    min_bytes = min_mb * 1_048_576
    found = 0
    for file in folder.rglob('*'):
        if file.is_file() and file.stat().st_size > min_bytes:
            size_mb = file.stat().st_size / 1_048_576
            print(f"{size_mb:.2f} MB {file}")
            found += 1
    print(f"Found {found} files larger than {min_mb} MB")

def cmd_temp(_):
    with tempfile.TemporaryDirectory() as tmpdir:
        print(f"Created temp dir: {tmpdir}")
        temp_file = Path(tmpdir) / "demo.txt"
        temp_file.write_text("This file auto-deletes on exit.")
        print(f"Wrote: {temp_file}")
        input("Press Enter to delete temp dir...")
    print("Temp dir deleted.")

def cmd_sort(args):
    folder = args.folder
    moved = 0
    for file in folder.iterdir():
        if file.is_file() and file.suffix:
            target_dir = folder / file.suffix[1:].lower()
            target_dir.mkdir(exist_ok=True)
            shutil.move(str(file), target_dir / file.name)
            print(f"Moved {file.name} -> {target_dir.name}/")
            moved += 1
    print(f"Total moved: {moved}")

def cmd_sanitize(args):
    name = args.name
    safe = "".join(c for c in name if c.isalnum() or c in "._- ").strip()
    safe = safe.replace(" ", "_")
    result = safe or "unnamed"
    print(result)

def main():
    parser = argparse.ArgumentParser(
        description="Day 11: Stdlib File & OS Power Tools",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("inspect", help="Show path metadata")
    p.add_argument("path", type=Path)
    p.set_defaults(func=cmd_inspect)

    p = sub.add_parser("rename", help="Bulk add prefix to files")
    p.add_argument("folder", type=Path)
    p.add_argument("prefix", help="Text to prepend")
    p.add_argument("ext", help="Extension like .txt")
    p.set_defaults(func=cmd_rename)

    p = sub.add_parser("tree", help="Print directory tree")
    p.add_argument("folder", type=Path)
    p.set_defaults(func=cmd_tree)

    p = sub.add_parser("copy", help="Safe copy files")
    p.add_argument("src", type=Path)
    p.add_argument("dst", type=Path)
    p.add_argument("--force", action="store_true", help="Overwrite if exists")
    p.set_defaults(func=cmd_copy)

    p = sub.add_parser("zip", help="Zip a folder")
    p.add_argument("folder", type=Path)
    p.add_argument("output", help="Output name without .zip")
    p.set_defaults(func=cmd_zip)

    p = sub.add_parser("du", help="Disk usage per subfolder")
    p.add_argument("folder", type=Path)
    p.set_defaults(func=cmd_du)

    p = sub.add_parser("large", help="Find large files")
    p.add_argument("folder", type=Path)
    p.add_argument("--min", type=int, default=100, help="Min size in MB")
    p.set_defaults(func=cmd_large)

    p = sub.add_parser("temp", help="Demo temp directory")
    p.set_defaults(func=cmd_temp)

    p = sub.add_parser("sort", help="Sort files by extension")
    p.add_argument("folder", type=Path)
    p.set_defaults(func=cmd_sort)

    p = sub.add_parser("sanitize", help="Make safe filename")
    p.add_argument("name", help="String to sanitize")
    p.set_defaults(func=cmd_sanitize)

    args = parser.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()