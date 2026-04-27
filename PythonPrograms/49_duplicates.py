#!/usr/bin/env python3
import os
import hashlib
import argparse
import shutil
import csv
from collections import defaultdict
from pathlib import Path
from datetime import datetime

class DuplicateFinder:
    def __init__(self, folder, recursive=True, min_size=1):
        self.folder = Path(folder).resolve()
        self.recursive = recursive
        self.min_size = min_size # bytes, ignore tiny files
        self.hash_cache = {}

    def get_files(self, extensions=None):
        pattern = '**/*' if self.recursive else '*'
        files = []
        for f in self.folder.glob(pattern):
            if not f.is_file() or f.is_symlink():
                continue
            if f.name.startswith('.'):
                continue
            if f.stat().st_size < self.min_size:
                continue
            if extensions:
                ext_set = {e.lower().lstrip('.') for e in extensions}
                if f.suffix.lower().lstrip('.') not in ext_set:
                    continue
            files.append(f)
        return files

    def get_file_hash(self, filepath, chunk_size=8192):
        """MD5 hash, reads in chunks for large files"""
        if filepath in self.hash_cache:
            return self.hash_cache[filepath]

        hasher = hashlib.md5()
        try:
            with open(filepath, 'rb') as f:
                while chunk := f.read(chunk_size):
                    hasher.update(chunk)
            file_hash = hasher.hexdigest()
            self.hash_cache[filepath] = file_hash
            return file_hash
        except (IOError, OSError):
            return None

    def find_duplicates(self, extensions=None, keep='oldest'):
        print(f"Scanning {self.folder}...")
        files = self.get_files(extensions)
        print(f"Found {len(files)} files to check")

        # Step 1: Group by size
        size_map = defaultdict(list)
        for f in files:
            size_map[f.stat().st_size].append(f)

        # Step 2: For same-size files, check hash
        duplicates = []
        potential_groups = [g for g in size_map.values() if len(g) > 1]
        print(f"Checking {len(potential_groups)} groups with matching sizes...")

        for group in potential_groups:
            hash_map = defaultdict(list)
            for filepath in group:
                file_hash = self.get_file_hash(filepath)
                if file_hash:
                    hash_map[file_hash].append(filepath)

            for file_hash, paths in hash_map.items():
                if len(paths) > 1:
                    # Sort to decide which to keep
                    if keep == 'oldest':
                        paths.sort(key=lambda p: p.stat().st_mtime)
                    elif keep == 'newest':
                        paths.sort(key=lambda p: p.stat().st_mtime, reverse=True)
                    elif keep == 'shortest':
                        paths.sort(key=lambda p: len(str(p)))
                    duplicates.append({
                        'hash': file_hash,
                        'size': paths[0].stat().st_size,
                        'keep': paths[0],
                        'dupes': paths[1:]
                    })

        return duplicates

    def format_size(self, bytes_size):
        for unit in ['B', 'KB', 'MB', 'GB']:
            if bytes_size < 1024:
                return f"{bytes_size:.1f} {unit}"
            bytes_size /= 1024
        return f"{bytes_size:.1f} TB"

    def print_report(self, duplicates):
        if not duplicates:
            print("\nNo duplicates found")
            return

        total_wasted = sum(d['size'] * len(d['dupes']) for d in duplicates)
        total_files = sum(len(d['dupes']) for d in duplicates)

        print(f"\nFound {len(duplicates)} sets of duplicates")
        print(f"Total duplicate files: {total_files}")
        print(f"Wasted space: {self.format_size(total_wasted)}\n")

        for i, group in enumerate(duplicates, 1):
            print(f"Group {i}: {self.format_size(group['size'])} each, {len(group['dupes'])} dupes")
            print(f" KEEP: {group['keep']}")
            for dupe in group['dupes']:
                print(f" DUPE: {dupe}")
            print()

    def move_duplicates(self, duplicates, target_folder):
        target = Path(target_folder).resolve()
        target.mkdir(exist_ok=True)

        moved = 0
        for group in duplicates:
            for dupe in group['dupes']:
                try:
                    dest = target / dupe.name
                    # Handle name collision in target
                    counter = 1
                    while dest.exists():
                        dest = target / f"{dupe.stem}_{counter}{dupe.suffix}"
                        counter += 1
                    shutil.move(str(dupe), str(dest))
                    print(f"Moved: {dupe.name}")
                    moved += 1
                except Exception as e:
                    print(f"Failed to move {dupe.name}: {e}")
        print(f"\nMoved {moved} files to {target}")

    def export_csv(self, duplicates, output_file='duplicates.csv'):
        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Group', 'Status', 'Path', 'Size_Bytes', 'Modified', 'MD5'])
            for i, group in enumerate(duplicates, 1):
                mtime = datetime.fromtimestamp(group['keep'].stat().st_mtime).isoformat()
                writer.writerow([i, 'KEEP', group['keep'], group['size'], mtime, group['hash']])
                for dupe in group['dupes']:
                    mtime = datetime.fromtimestamp(dupe.stat().st_mtime).isoformat()
                    writer.writerow([i, 'DUPE', dupe, group['size'], mtime, group['hash']])
        print(f"Report exported to {output_file}")

    def generate_delete_script(self, duplicates, script_file='delete_dupes.sh'):
        with open(script_file, 'w') as f:
            f.write("#!/bin/bash\n# Delete duplicate files - REVIEW BEFORE RUNNING\n\n")
            for group in duplicates:
                f.write(f"# Keep: {group['keep']}\n")
                for dupe in group['dupes']:
                    # Escape single quotes for shell
                    path = str(dupe).replace("'", "'\\''")
                    f.write(f"rm '{path}'\n")
                f.write("\n")
        os.chmod(script_file, 0o755)
        print(f"Delete script generated: {script_file}")
        print("Review it, then run: bash delete_dupes.sh")

def main():
    parser = argparse.ArgumentParser(description='Find duplicate files by content')
    parser.add_argument('folder', help='Folder to scan')
    parser.add_argument('--recursive', '-r', action='store_true', default=True, help='Scan subdirs')
    parser.add_argument('--ext', nargs='+', help='Filter extensions: jpg png pdf')
    parser.add_argument('--min-size', type=int, default=1024, help='Min file size in bytes, default 1KB')
    parser.add_argument('--keep', choices=['oldest', 'newest', 'shortest'], default='oldest',
                       help='Which file to keep from each dupe group')
    parser.add_argument('--move', metavar='FOLDER', help='Move duplicates to this folder')
    parser.add_argument('--csv', metavar='FILE', help='Export report to CSV')
    parser.add_argument('--delete-script', action='store_true', help='Generate bash delete script')
    parser.add_argument('--execute', action='store_true', help='Required for --move to actually move files')

    args = parser.parse_args()

    finder = DuplicateFinder(args.folder, args.recursive, args.min_size)
    dupes = finder.find_duplicates(args.ext, args.keep)
    finder.print_report(dupes)

    if not dupes:
        return

    if args.csv:
        finder.export_csv(dupes, args.csv)

    if args.delete_script:
        finder.generate_delete_script(dupes)

    if args.move:
        if args.execute:
            confirm = input(f"\nMove {sum(len(d['dupes']) for d in dupes)} files to {args.move}? [y/N]: ")
            if confirm.lower() == 'y':
                finder.move_duplicates(dupes, args.move)
            else:
                print("Cancelled")
        else:
            print(f"\nDRY RUN: Would move duplicates to {args.move}")
            print("Add --execute to actually move files")

if __name__ == '__main__':
    main()