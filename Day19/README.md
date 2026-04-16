# Day 19: Databases & Persistence

**Focus**: SQL and key-value stores built into Python.

## Core Modules

| Module | Use Case |
| --- | --- |
| `sqlite3` | Full SQL database in one file |
| `dbm` | Simple string key/value DB |
| `shelve` | Pickle + dbm: store Python objects |
| `contextlib` | Auto-close DB connections |

## Programs

| File | Concept | Example |
| --- | --- | --- |
| 01_init_db.py | CREATE TABLE | `python 01_init_db.py app.db` |
| 02_insert.py | INSERT | `python 02_insert.py app.db "ash" "ash@mail.com"` |
| 03_query_all.py | SELECT * | `python 03_query_all.py app.db` |
| 04_search.py | WHERE LIKE | `python 04_search.py app.db "as"` |
| 05_update.py | UPDATE | `python 05_update.py app.db 1 "new@mail.com"` |
| 06_delete.py | DELETE | `python 06_delete.py app.db 1` |
| 07_dump_csv.py | Export to CSV | `python 07_dump_csv.py app.db users out.csv` |
| 08_shelve_set.py | shelve write | `python 08_shelve_set.py cache.db user1 '{"score":100}'` |
| 09_shelve_get.py | shelve read | `python 09_shelve_get.py cache.db user1` |
| 10_db_info.py | sqlite_master | `python 10_db_info.py app.db` |
| 11_backup.py | backup API | `python 11_backup.py app.db app.bak.db` |
| 12_transaction.py | commit/rollback | `python 12_transaction.py app.db` |
| 13_schema.py | SHOW CREATE | `python 13_schema.py app.db users` |
| 14_count_rows.py | COUNT(*) | `python 14_count_rows.py app.db users "name LIKE 'a%'"` |
| 15_pragma.py | PRAGMA | `python 15_pragma.py app.db table_info users` |
