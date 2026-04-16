# Day 11: Python Stdlib Power Tools — File & OS

This is Day 11 of the "Stdlib Power Tools" track. Goal: master Python's built-in file system tools so you can automate anything without installing packages.

No dependencies. Python 3.7+ only.

## Core Modules Covered

| Module | Why It Matters |
| --- | --- |
| `pathlib` | Modern, cross-platform paths. Replaces `os.path` for most tasks. |
| `shutil` | High-level file ops: copy trees, move, make archives. |
| `os` | Low-level OS interface, env vars, stat info. |
| `glob` | Find files with wildcards like `*.csv` or `**/*.py`. |
| `tempfile` | Secure temp files/dirs that auto-cleanup. |

## 10 Tools Included in Day11Files.py

| Command | Description | Example |
| --- | --- | --- |
| `inspect` | Show metadata for any path | `python Day11Files.py inspect README.md` |
| `rename` | Add prefix to files by extension | `python Day11Files.py rename ./notes "arc_" .txt` |
| `tree` | Print recursive directory tree | `python Day11Files.py tree ./src` |
| `copy` | Safe copy with overwrite guard | `python Day11Files.py copy a.txt b.txt --force` |
| `zip` | Create .zip from folder | `python Day11Files.py zip ./photos backup_2026` |
| `du` | Disk usage per subfolder in MB | `python Day11Files.py du ~/Downloads` |
| `large` | Find files > N MB | `python Day11Files.py large ./Videos --min 500` |
| `temp` | Demo temp workspace | `python Day11Files.py temp` |
| `sort` | Move files into ext folders | `python Day11Files.py sort ./Desktop` |
| `sanitize` | Convert string to safe filename | `python Day11Files.py sanitize "My: File?.txt"` |

See all commands
python Day11Files.py --help

Try one
python Day11Files.py tree .
