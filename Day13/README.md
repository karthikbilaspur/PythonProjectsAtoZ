# Day 13: Date, Time & System Info

Day 13 of "Stdlib Power Tools". Master Python's built-in time and system modules. Zero pip installs.

## Core Modules

| Module | Use Case |
| --- | --- |
| `datetime` | Date math, parsing, formatting. `date`, `datetime`, `timedelta` |
| `time` | Sleep, performance timing with `perf_counter` |
| `calendar` | Generate text calendars, check leap years |
| `platform` | OS, machine, Python version info |
| `sys` | Interpreter info, command line args, exit codes |

## 10 Tools Included

| Command | Description | Example |
| --- | --- | --- |
| `days-until` | Days until target date | `python Day13Files.py days-until 2026-12-31` |
| `uptime` | Measure elapsed time | `python Day13Files.py uptime` |
| `calendar` | Show current month | `python Day13Files.py calendar` |
| `tz-convert` | Convert IST to UTC | `python Day13Files.py tz-convert "2026-04-09 15:00"` |
| `sysinfo` | Print system snapshot | `python Day13Files.py sysinfo` |
| `age` | Calculate age from DOB | `python Day13Files.py age 2000-01-01` |
| `deadline` | Check if date < 7 days away | `python Day13Files.py deadline 2026-04-15` |
| `timer` | Countdown timer | `python Day13Files.py timer 10` |
| `weekday` | What weekday was date | `python Day13Files.py weekday 2026-01-01` |
| `timestamp` | ISO + filename timestamps | `python Day13Files.py timestamp` |

## Quick Start
```bash
python Day13Files.py --help
python Day13Files.py sysinfo
python Day13Files.py days-until 2027-01-01