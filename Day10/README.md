# Day 10: Modules & Packages in Python

## Topics Covered
This day covers organizing and reusing Python code:
1. **Modules**: Any `.py` file. `import dice` to reuse code.
2. **`__name__ == "__main__"`**: Makes file both importable and runnable.
3. **Packages**: Folder with `__init__.py`. Groups related modules.
4. **Absolute Imports**: `from project.utils.helpers import greet`
5. **Relative Imports**: `from.validators import is_email` inside package.
6. **Standard Library**: `os`, `sys`, `json`, `csv`, `datetime`, `collections`
7. **Third-Party**: `pip install requests` then `import requests`
8. **Virtual Environments**: `python -m venv env` isolates dependencies
9. **sys.path**: List of dirs Python searches for imports
10. **__all__**: Controls `from module import *`

## Files
| File | Concept | What It Does |
| --- | --- | --- |
| dice.py | Module + CLI + __main__ | Roll dice, works as import or script |
| stats/ | Package | Mean, median, stddev with __init__ API |
| config_loader.py | json + os + errors | Load settings.json with fallbacks |
| csv_utils.py | csv + comprehensions | Read CSV, filter, aggregate |
| file_utils.py | os + sys + datetime | List files with metadata |
| calculator.py | sys.argv + __main__ | CLI calc: add/sub/mul/div |
| date_utils.py | datetime | Date math, weekends, business days |
| api_demo.py | requests + exceptions | Call APIs safely with timeout |
| project/ | Full structure | main.py + config.py + utils/ package |
| Day10Files.py | Runner | Imports and demos programs |

## How to Run
1. Run any single file: `python dice.py 20 2`
2. Run calculator: `python calculator.py add 10 5`
3. Run everything: `python Day10Files.py`
4. For packages: `python -m stats.mean` or import in Python shell

## Key Takeaways
1. Split code into modules when a file gets >200 lines or has distinct jobs.
2. Use `if __name__ == "__main__":` so your module can be tested standalone.
3. Packages = folders with `__init__.py`. Use them to avoid name clashes.
4. Always use venv for projects: `python -m venv.venv` then activate.
5. Absolute imports are clearer than relative. Use relative inside packages.
6. `pip install` third-party libs. Pin versions in requirements.txt for teams.

Next: You can now build real projects with multiple files, configs, and dependencies.