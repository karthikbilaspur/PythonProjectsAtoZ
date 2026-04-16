# Day 12: Data Formats & Serialization

Day 12 of "Stdlib Power Tools". Master Python's built-in data formats: JSON, CSV, INI, and Pickle. Zero pip installs.

## Core Modules

| Module | Use Case |
| --- | --- |
| `json` | APIs, web data, configs. `loads`, `dumps` |
| `csv` | Spreadsheets, logs, tabular data. `DictReader` |
| `configparser` | `.ini` files for app settings |
| `pickle` | Save/load any Python object to disk |

## 10 Tools Included

| Command | Description | Example |
| --- | --- | --- |
| `json-pretty` | Format JSON readable | `python Day12Files.py json-pretty data.json` |
| `csv2json` | Convert CSV to JSON | `python Day12Files.py csv2json data.csv` |
| `ini-read` | Print INI sections | `python Day12Files.py ini-read config.ini` |
| `pickle-cache` | Demo pickle cache | `python Day12Files.py pickle-cache` |
| `json-check` | Validate JSON | `python Day12Files.py json-check data.json` |
| `csv-col` | Extract CSV column | `python Day12Files.py csv-col data.csv email` |
| `ini-gen` | Create default INI | `python Day12Files.py ini-gen settings.ini` |
| `merge-json` | Merge two JSON files | `python Day12Files.py merge-json a.json b.json out.json` |
| `pickle-info` | Inspect pickle file | `python Day12Files.py pickle-info cache.pkl` |
| `csv-stats` | Row/col/blank count | `python Day12Files.py csv-stats data.csv` |

## Quick Start
```bash
python Day12Files.py --help
python Day12Files.py csv2json sample.csv