#!/usr/bin/env python3
import os
import re
import json
import argparse
from datetime import datetime
from pathlib import Path

LOG_FILE = '.rename_log.json'

class BulkRenamer:
    def __init__(self, folder, recursive=False, dry_run=True):
        self.folder = Path(folder).resolve()
        self.recursive = recursive
        self.dry_run = dry_run
        self.log = []
        self.counter = 1

    def get_files(self, extensions=None, ignore_hidden=True):
        pattern = '**/*' if self.recursive else '*'
        files = [f for f in self.folder.glob(pattern) if f.is_file()]

        if ignore_hidden:
            files = [f for f in files if not f.name.startswith('.')]

        if extensions:
            ext_set = {e.lower().lstrip('.') for e in extensions}
            files = [f for f in files if f.suffix.lower().lstrip('.') in ext_set]

        return sorted(files)

    def generate_name(self, old_path, find=None, replace=None, prefix=None, 
                     suffix=None, new_pattern=None, use_date=False, start_num=1):
        name = old_path.stem
        ext = old_path.suffix

        # Apply regex find/replace
        if find is not None:
            name = re.sub(find, replace or '', name)

        # Apply new pattern with numbering: {name}, {num}, {date}
        if new_pattern:
            name = new_pattern
            name = name.replace('{oldname}', old_path.stem)
            name = name.replace('{num}', f"{self.counter:03d}")
            name = name.replace('{date}', datetime.now().strftime('%Y%m%d'))
            self.counter += 1
        else:
            if prefix:
                name = f"{prefix}{name}"
            if suffix:
                name = f"{name}{suffix}"
            if use_date:
                date_str = datetime.fromtimestamp(old_path.stat().st_mtime).strftime('%Y%m%d')
                name = f"{date_str}_{name}"

        return f"{name}{ext}"

    def check_collision(self, new_paths):
        """Check if any new paths collide with each other or existing files"""
        seen = set()
        for path in new_paths:
            if path in seen:
                raise ValueError(f"Name collision: {path.name} generated twice")
            seen.add(path)
            if path.exists() and path not in [f for f in self.get_files()]:
                raise ValueError(f"Target exists: {path.name}")

    def rename(self, extensions=None, find=None, replace=None, prefix=None,
               suffix=None, new_pattern=None, use_date=False, start_num=1):
        self.counter = start_num
        files = self.get_files(extensions)
        
        if not files:
            print("No files found matching criteria")
            return

        operations = []
        for old_path in files:
            new_name = self.generate_name(
                old_path, find, replace, prefix, suffix, 
                new_pattern, use_date, start_num
            )
            new_path = old_path.parent / new_name
            
            if old_path.name == new_name:
                continue
                
            operations.append((old_path, new_path))

        if not operations:
            print("No files need renaming")
            return

        # Collision check
        try:
            self.check_collision([new for _, new in operations])
        except ValueError as e:
            print(f"Error: {e}")
            return

        # Show plan
        print(f"{'DRY RUN: ' if self.dry_run else ''}Planned operations: {len(operations)}")
        for old, new in operations[:10]:  # show first 10
            print(f"  {old.name} -> {new.name}")
        if len(operations) > 10:
            print(f"  ... and {len(operations) - 10} more")

        if self.dry_run:
            print("\nUse --execute to actually rename files")
            return

        # Execute
        confirm = input(f"\nRename {len(operations)} files? [y/N]: ")
        if confirm.lower() != 'y':
            print("Cancelled")
            return

        for old_path, new_path in operations:
            try:
                old_path.rename(new_path)
                self.log.append({"old": str(old_path), "new": str(new_path)})
                print(f"Renamed: {old_path.name} -> {new_path.name}")
            except Exception as e:
                print(f"Failed {old_path.name}: {e}")

        self.save_log()

    def save_log(self):
        if self.log:
            log_path = self.folder / LOG_FILE
            with open(log_path, 'w') as f:
                json.dump({
                    "timestamp": datetime.now().isoformat(),
                    "operations": self.log
                }, f, indent=2)
            print(f"\nUndo log saved to {log_path}")

    def undo(self):
        log_path = self.folder / LOG_FILE
        if not log_path.exists():
            print("No undo log found")
            return

        with open(log_path, 'r') as f:
            data = json.load(f)

        print(f"Undoing {len(data['operations'])} operations from {data['timestamp']}")
        for op in reversed(data['operations']):
            old = Path(op['new'])
            new = Path(op['old'])
            if old.exists():
                old.rename(new)
                print(f"Restored: {old.name} -> {new.name}")
            else:
                print(f"Skip: {old.name} not found")

        log_path.unlink()
        print("Undo complete, log deleted")

def main():
    parser = argparse.ArgumentParser(description='Bulk File Renamer')
    parser.add_argument('folder', help='Target folder path')
    parser.add_argument('--execute', action='store_true', help='Actually rename, else dry-run')
    parser.add_argument('--recursive', '-r', action='store_true', help='Include subdirectories')
    parser.add_argument('--ext', nargs='+', help='Filter by extensions: jpg png')
    parser.add_argument('--find', help='Regex pattern to find')
    parser.add_argument('--replace', default='', help='Replace with this text')
    parser.add_argument('--prefix', help='Add prefix to filename')
    parser.add_argument('--suffix', help='Add suffix to filename')
    parser.add_argument('--pattern', help='New name pattern: {oldname}_{num} or vacation_{num}')
    parser.add_argument('--date', action='store_true', help='Prefix with file modified date')
    parser.add_argument('--start', type=int, default=1, help='Starting number for {num}')
    parser.add_argument('--undo', action='store_true', help='Undo last rename operation')

    args = parser.parse_args()

    renamer = BulkRenamer(args.folder, args.recursive, dry_run=not args.execute)

    if args.undo:
        renamer.undo()
    else:
        renamer.rename(
            extensions=args.ext,
            find=args.find,
            replace=args.replace,
            prefix=args.prefix,
            suffix=args.suffix,
            new_pattern=args.pattern,
            use_date=args.date,
            start_num=args.start
        )

if __name__ == '__main__':
    main()