# Day 21: Context Managers & Descriptors

**Focus**: Resource safety and attribute control. Master `with` and descriptors.

## Core Modules

| Module | Use Case |

| --- | --- |
| `contextlib` | `@contextmanager`, `ExitStack`, `suppress` |
| `__enter__`/`__exit__` | Custom context managers |
| `__get__`/`__set__` | Descriptors |
| `functools.cached_property` | Auto-caching property |
| `weakref` | Non-owning references |

## Programs

| File | Concept | Example |

| --- | --- | --- |
| 01_timer.py | @contextmanager | `python 01_timer.py --work 0.2` |
| 02_cd.py | chdir context | `python 02_cd.py /tmp` |
| 03_suppress.py | suppress errors | `python 03_suppress.py missing.txt` |
| 04_tempdir.py | TemporaryDirectory | `python 04_tempdir.py` |
| 05_filelock.py | File lock | `python 05_filelock.py lockfile` |
| 06_exitstack.py | ExitStack | `python 06_exitstack.py a.txt b.txt` |
| 07_lazyprop.py | Lazy descriptor | `python 07_lazyprop.py 100000` |
| 08_typed.py | Type-checking descriptor | `python 08_typed.py ash 30` |
| 09_logblock.py | Logging context | `python 09_logblock.py --fail` |
| 10_redirect.py | redirect_stdout | `python 10_redirect.py out.txt hello` |
| 11_closing.py | closing() | `python 11_closing.py resource` |
| 12_nullcontext.py | Optional context | `python 12_nullcontext.py --log app.log` |
| 13_property.py | @property setter | `python 13_property.py 5` |
| 14_cached_property.py | cached_property | `python 14_cached_property.py 1000000` |
| 15_weakref_cache.py | WeakValueDictionary | `python 15_weakref_cache.py obj` |
