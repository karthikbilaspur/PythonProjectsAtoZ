# Day 14: Text Processing & Patterns

Day 14 of "Stdlib Power Tools". Master Python's built-in text tools. No regex libraries, no NLP packages. Just stdlib.

## Core Modules

| Module | Use Case |
| --- | --- |
| `re` | Regex: search, match, replace, extract patterns |
| `string` | Constants like `ascii_letters`, `punctuation`. Templates |
| `textwrap` | Wrap, fill, dedent, indent text for CLI output |
| `difflib` | Compare sequences, generate diffs, fuzzy match |

## 10 Tools Included

| Command | Description | Example |
| --- | --- | --- |
| `email` | Extract emails from file | `python Day14Files.py email notes.txt` |
| `slug` | Make URL-safe slug | `python Day14Files.py slug "Hello World!"` |
| `wrap` | Wrap text to width | `python Day14Files.py wrap essay.txt --width 80` |
| `diff` | Unified diff of 2 files | `python Day14Files.py diff old.txt new.txt` |
| `pwd` | Check password strength | `python Day14Files.py pwd "MyPass123!"` |
| `dedent` | Demo dedent multiline | `python Day14Files.py dedent` |
| `fuzzy` | Find close word match | `python Day14Files.py fuzzy "pythn"` |
| `strip-html` | Remove HTML tags | `python Day14Files.py strip-html page.html` |
| `freq` | Top 10 word frequency | `python Day14Files.py freq book.txt` |
| `banner` | Text in * border | `python Day14Files.py banner "Deploy Complete"` |

## Quick Start
```bash
python Day14Files.py --help
python Day14Files.py freq sample.txt
python Day14Files.py email contacts.txt