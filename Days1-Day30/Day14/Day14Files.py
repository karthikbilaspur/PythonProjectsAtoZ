#!/usr/bin/env python3
"""
Day 14: Text Processing & Patterns
10 stdlib programs in one CLI.
Usage: python Day14Files.py --help
Modules: re, string, textwrap, difflib
"""
import argparse
import difflib
import re
import string
import textwrap
from collections import Counter
from pathlib import Path

EMAIL_RE = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
TAG_RE = re.compile(r'<[^>]+>')

def cmd_email(args):
    text = args.file.read_text(encoding='utf-8')
    emails = sorted(set(EMAIL_RE.findall(text)))
    for e in emails:
        print(e)

def cmd_slug(args):
    text = args.text.lower()
    allowed = string.ascii_lowercase + string.digits + " -"
    text = "".join(c for c in text if c in allowed)
    print("-".join(text.split()).strip("-"))

def cmd_wrap(args):
    text = args.file.read_text(encoding='utf-8')
    print(textwrap.fill(text, width=args.width))

def cmd_diff(args):
    old = args.old.read_text(encoding='utf-8').splitlines()
    new = args.new.read_text(encoding='utf-8').splitlines()
    diff = difflib.unified_diff(old, new, fromfile=str(args.old), tofile=str(args.new), lineterm="")
    for line in diff:
        print(line)

def cmd_pwd(args):
    pwd = args.password
    checks = {
        "len": len(pwd) >= 8,
        "lower": bool(re.search(r'[a-z]', pwd)),
        "upper": bool(re.search(r'[A-Z]', pwd)),
        "digit": bool(re.search(r'\d', pwd)),
        "symbol": bool(re.search(r'[^a-zA-Z0-9]', pwd)),
    }
    print(f"Strength: {sum(checks.values())}/5")

def cmd_dedent(_):
    s = """
        Line 1
        Line 2
    """
    print(textwrap.dedent(s).strip())

def cmd_fuzzy(args):
    words = ["python", "java", "javascript", "rust", "go"]
    matches = difflib.get_close_matches(args.word, words, n=3, cutoff=0.6)
    print(f"Matches: {matches}")

def cmd_strip_html(args):
    html = args.file.read_text(encoding='utf-8')
    text = TAG_RE.sub('', html)
    print(re.sub(r'\n\s*\n', '\n\n', text).strip())

def cmd_freq(args):
    text = args.file.read_text(encoding='utf-8').lower()
    text = text.translate(str.maketrans('', '', string.punctuation))
    for word, n in Counter(text.split()).most_common(10):
        print(f"{word}: {n}")

def cmd_banner(args):
    lines = textwrap.wrap(args.text, 36)
    print("*" * 40)
    for line in lines:
        print(f"* {line.center(36)} *")
    print("*" * 40)

def main():
    p = argparse.ArgumentParser(description="Day 14: Text Processing Power Tools")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("email"); s.add_argument("file", type=Path); s.set_defaults(func=cmd_email)
    s = sub.add_parser("slug"); s.add_argument("text"); s.set_defaults(func=cmd_slug)
    s = sub.add_parser("wrap"); s.add_argument("file", type=Path); s.add_argument("--width", type=int, default=60); s.set_defaults(func=cmd_wrap)
    s = sub.add_parser("diff"); s.add_argument("old", type=Path); s.add_argument("new", type=Path); s.set_defaults(func=cmd_diff)
    s = sub.add_parser("pwd"); s.add_argument("password"); s.set_defaults(func=cmd_pwd)
    s = sub.add_parser("dedent"); s.set_defaults(func=cmd_dedent)
    s = sub.add_parser("fuzzy"); s.add_argument("word"); s.set_defaults(func=cmd_fuzzy)
    s = sub.add_parser("strip-html"); s.add_argument("file", type=Path); s.set_defaults(func=cmd_strip_html)
    s = sub.add_parser("freq"); s.add_argument("file", type=Path); s.set_defaults(func=cmd_freq)
    s = sub.add_parser("banner"); s.add_argument("text"); s.set_defaults(func=cmd_banner)

    args = p.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()