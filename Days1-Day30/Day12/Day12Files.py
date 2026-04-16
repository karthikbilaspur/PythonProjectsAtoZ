#!/usr/bin/env python3
"""
Day 12: Data Formats & Serialization
10 stdlib programs in one CLI.
Usage: python Day12Files.py --help
Modules: json, csv, configparser, pickle
"""
import argparse
import configparser
import csv
import json
import pickle
from pathlib import Path

def cmd_json_pretty(args):
    data = json.loads(args.file.read_text(encoding='utf-8'))
    print(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False))

def cmd_csv_to_json(args):
    with args.csv.open(encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    out = args.csv.with_suffix('.json')
    out.write_text(json.dumps(rows, indent=2), encoding='utf-8')
    print(f"Wrote {len(rows)} rows to {out}")

def cmd_config_read(args):
    cfg = configparser.ConfigParser()
    cfg.read(args.ini, encoding='utf-8')
    for section in cfg.sections():
        print(f"[{section}]")
        for k, v in cfg.items(section):
            print(f"{k} = {v}")
        print()

def cmd_pickle_cache(args):
    cache = Path("cache.pkl")
    if cache.exists():
        data = pickle.loads(cache.read_bytes())
        print(f"Cached: {data}")
    else:
        data = {'msg': 'hello', 'n': 42}
        cache.write_bytes(pickle.dumps(data))
        print(f"Created cache: {data}")

def cmd_json_validate(args):
    try:
        json.loads(args.file.read_text(encoding='utf-8'))
        print("Valid JSON")
    except json.JSONDecodeError as e:
        print(f"Invalid JSON at line {e.lineno}, col {e.colno}: {e.msg}")

def cmd_csv_column(args):
    with args.csv.open(encoding='utf-8') as f:
        values = [row[args.column] for row in csv.DictReader(f)]
    out = args.csv.with_suffix(f'.{args.column}.txt')
    out.write_text("\n".join(values), encoding='utf-8')
    print(f"Wrote {len(values)} lines to {out}")

def cmd_ini_gen(args):
    if args.ini.exists():
        print(f"{args.ini} exists")
        return
    cfg = configparser.ConfigParser()
    cfg['app'] = {'name': 'MyApp', 'debug': 'false'}
    with args.ini.open('w', encoding='utf-8') as f:
        cfg.write(f)
    print(f"Created {args.ini}")

def cmd_merge_json(args):
    a = json.loads(args.a.read_text(encoding='utf-8'))
    b = json.loads(args.b.read_text(encoding='utf-8'))
    merged = {**a, **b} if isinstance(a, dict) else a + b
    args.out.write_text(json.dumps(merged, indent=2), encoding='utf-8')
    print(f"Merged into {args.out}")

def cmd_pickle_inspect(args):
    data = pickle.loads(args.pkl.read_bytes())
    print(f"Type: {type(data)}")
    print(f"Repr: {repr(data)[:200]}")

def cmd_csv_stats(args):
    with args.csv.open(encoding='utf-8') as f:
        rows = list(csv.reader(f))
    r, c = len(rows) - 1, len(rows[0]) if rows else 0
    blanks = sum(1 for row in rows for cell in row if cell == "")
    print(f"Rows: {r}, Columns: {c}, Blanks: {blanks}")

def main():
    p = argparse.ArgumentParser(description="Day 12: Data Format Power Tools")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("json-pretty"); s.add_argument("file", type=Path); s.set_defaults(func=cmd_json_pretty)
    s = sub.add_parser("csv2json"); s.add_argument("csv", type=Path); s.set_defaults(func=cmd_csv_to_json)
    s = sub.add_parser("ini-read"); s.add_argument("ini", type=Path); s.set_defaults(func=cmd_config_read)
    s = sub.add_parser("pickle-cache"); s.set_defaults(func=cmd_pickle_cache)
    s = sub.add_parser("json-check"); s.add_argument("file", type=Path); s.set_defaults(func=cmd_json_validate)
    s = sub.add_parser("csv-col"); s.add_argument("csv", type=Path); s.add_argument("column"); s.set_defaults(func=cmd_csv_column)
    s = sub.add_parser("ini-gen"); s.add_argument("ini", type=Path); s.set_defaults(func=cmd_ini_gen)
    s = sub.add_parser("merge-json"); s.add_argument("a", type=Path); s.add_argument("b", type=Path); s.add_argument("out", type=Path); s.set_defaults(func=cmd_merge_json)
    s = sub.add_parser("pickle-info"); s.add_argument("pkl", type=Path); s.set_defaults(func=cmd_pickle_inspect)
    s = sub.add_parser("csv-stats"); s.add_argument("csv", type=Path); s.set_defaults(func=cmd_csv_stats)

    args = p.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()