#!/usr/bin/env python3
import sqlite3
import argparse
import csv
import json
import shutil
from pathlib import Path
from datetime import datetime
from contextlib import contextmanager

class SQLiteManager:
    def __init__(self, db_path):
        self.db_path = Path(db_path)
        self.conn = None
        self.backup_dir = self.db_path.parent / '.db_backups'

    def connect(self):
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row # access columns by name
        self.conn.execute("PRAGMA foreign_keys = ON")
        return self.conn

    def close(self):
        if self.conn:
            self.conn.close()

    @contextmanager
    def transaction(self):
        """Context manager for transactions with auto rollback"""
        cursor = self.conn.cursor()
        try:
            yield cursor
            self.conn.commit()
        except Exception as e:
            self.conn.rollback()
            raise e

    def backup(self):
        """Create timestamped backup before destructive operations"""
        if not self.db_path.exists():
            return None
        self.backup_dir.mkdir(exist_ok=True)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_path = self.backup_dir / f"{self.db_path.stem}_{timestamp}.db"
        shutil.copy2(self.db_path, backup_path)
        return backup_path

    def list_tables(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
        return [row[0] for row in cursor.fetchall()]

    def describe_table(self, table):
        cursor = self.conn.cursor()
        cursor.execute(f"PRAGMA table_info({table})")
        cols = cursor.fetchall()
        if not cols:
            return None

        print(f"\nTable: {table}")
        print(f"{'CID':<4} {'Name':<20} {'Type':<12} {'NotNull':<8} {'Default':<12} {'PK'}")
        print("-" * 70)
        for col in cols:
            print(f"{col['cid']:<4} {col['name']:<20} {col['type']:<12} "
                  f"{col['notnull']:<8} {str(col['dflt_value']):<12} {col['pk']}")
        return cols

    def create_table(self, table, columns):
        """
        columns: list of tuples (name, type, constraints)
        Example: [('id', 'INTEGER', 'PRIMARY KEY'), ('name', 'TEXT', 'NOT NULL')]
        """
        col_defs = []
        for col in columns:
            name, col_type = col[0], col[1]
            constraints = col[2] if len(col) > 2 else ''
            col_defs.append(f"{name} {col_type} {constraints}".strip())

        sql = f"CREATE TABLE IF NOT EXISTS {table} ({', '.join(col_defs)})"
        with self.transaction() as cur:
            cur.execute(sql)
        print(f"Table '{table}' created")

    def drop_table(self, table, execute=False):
        if not execute:
            print(f"DRY RUN: Would drop table '{table}'")
            print("Use --execute to confirm")
            return

        confirm = input(f"Drop table '{table}'? This cannot be undone! [y/N]: ")
        if confirm.lower()!= 'y':
            print("Cancelled")
            return

        backup_path = self.backup()
        with self.transaction() as cur:
            cur.execute(f"DROP TABLE {table}")
        print(f"Table '{table}' dropped. Backup: {backup_path}")

    def add_column(self, table, col_name, col_type, default=None):
        sql = f"ALTER TABLE {table} ADD COLUMN {col_name} {col_type}"
        if default is not None:
            sql += f" DEFAULT {repr(default)}"
        with self.transaction() as cur:
            cur.execute(sql)
        print(f"Column '{col_name}' added to {table}")

    def insert(self, table, data):
        """
        data: dict or list of dicts for batch insert
        """
        if isinstance(data, dict):
            data = [data]

        if not data:
            return

        columns = data[0].keys()
        placeholders = ', '.join(['?' for _ in columns])
        sql = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})"

        values = [tuple(row[col] for col in columns) for row in data]

        with self.transaction() as cur:
            cur.executemany(sql, values)
            lastrowid = cur.lastrowid

        print(f"Inserted {len(data)} rows into '{table}'. Last ID: {lastrowid}")
        return lastrowid

    def select(self, table, columns='*', where=None, order_by=None, limit=None):
        sql = f"SELECT {columns} FROM {table}"
        params = []

        if where:
            sql += f" WHERE {where['clause']}"
            params.extend(where.get('params', []))
        if order_by:
            sql += f" ORDER BY {order_by}"
        if limit:
            sql += f" LIMIT {limit}"

        cursor = self.conn.cursor()
        cursor.execute(sql, params)
        return cursor.fetchall()

    def update(self, table, data, where, execute=False):
        set_clause = ', '.join([f"{k} =?" for k in data.keys()])
        sql = f"UPDATE {table} SET {set_clause}"
        params = list(data.values())

        if where:
            sql += f" WHERE {where['clause']}"
            params.extend(where.get('params', []))

        if not execute:
            # Show what would be updated
            check_sql = f"SELECT COUNT(*) FROM {table}"
            if where:
                check_sql += f" WHERE {where['clause']}"
            cursor = self.conn.cursor()
            cursor.execute(check_sql, where.get('params', []))
            count = cursor.fetchone()[0]
            print(f"DRY RUN: Would update {count} rows in '{table}'")
            print(f"SET: {data}")
            print("Use --execute to confirm")
            return count

        backup_path = self.backup()
        with self.transaction() as cur:
            cur.execute(sql, params)
            count = cur.rowcount
        print(f"Updated {count} rows in '{table}'. Backup: {backup_path}")
        return count

    def delete(self, table, where, execute=False):
        sql = f"DELETE FROM {table}"
        params = []

        if where:
            sql += f" WHERE {where['clause']}"
            params.extend(where.get('params', []))

        if not execute:
            check_sql = f"SELECT COUNT(*) FROM {table}"
            if where:
                check_sql += f" WHERE {where['clause']}"
            cursor = self.conn.cursor()
            cursor.execute(check_sql, where.get('params', []))
            count = cursor.fetchone()[0]
            print(f"DRY RUN: Would delete {count} rows from '{table}'")
            print("Use --execute to confirm")
            return count

        confirm = input(f"Delete rows from '{table}'? [y/N]: ")
        if confirm.lower()!= 'y':
            print("Cancelled")
            return

        backup_path = self.backup()
        with self.transaction() as cur:
            cur.execute(sql, params)
            count = cur.rowcount
        print(f"Deleted {count} rows from '{table}'. Backup: {backup_path}")
        return count

    def export_csv(self, table, output_file, where=None):
        rows = self.select(table, where=where)
        if not rows:
            print("No data to export")
            return

        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(rows[0].keys()) # headers
            writer.writerows([tuple(row) for row in rows])
        print(f"Exported {len(rows)} rows to {output_file}")

    def import_csv(self, table, input_file):
        with open(input_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            data = list(reader)

        if data:
            self.insert(table, data)
        else:
            print("No data in CSV")

    def export_json(self, table, output_file, where=None):
        rows = self.select(table, where=where)
        data = [dict(row) for row in rows]
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, default=str)
        print(f"Exported {len(data)} rows to {output_file}")

    def execute_raw(self, sql, params=None):
        """Execute raw SQL - dangerous but powerful"""
        with self.transaction() as cur:
            cur.execute(sql, params or [])
            if sql.strip().upper().startswith('SELECT'):
                return cur.fetchall()
            return cur.rowcount

    def print_table(self, rows, max_width=30):
        if not rows:
            print("No results")
            return

        headers = rows[0].keys()
        # Calculate column widths
        widths = {h: len(h) for h in headers}
        for row in rows:
            for h in headers:
                widths[h] = max(widths[h], min(len(str(row[h])), max_width))

        # Print header
        header_line = " | ".join(h.ljust(widths[h]) for h in headers)
        print(header_line)
        print("-" * len(header_line))

        # Print rows
        for row in rows:
            line = " | ".join(str(row[h])[:max_width].ljust(widths[h]) for h in headers)
            print(line)

def main():
    parser = argparse.ArgumentParser(description='SQLite CRUD Manager')
    parser.add_argument('database', help='Path to SQLite database file')
    subparsers = parser.add_subparsers(dest='command', required=True)

    # List tables
    subparsers.add_parser('tables', help='List all tables')

    # Describe
    desc_p = subparsers.add_parser('describe', help='Describe table schema')
    desc_p.add_argument('table')

    # Create table
    create_p = subparsers.add_parser('create', help='Create table')
    create_p.add_argument('table')
    create_p.add_argument('columns', nargs='+', help='col:type:constraints, e.g. id:INTEGER:PRIMARY KEY')

    # Insert
    insert_p = subparsers.add_parser('insert', help='Insert row')
    insert_p.add_argument('table')
    insert_p.add_argument('data', help='JSON: {"name":"Alice","age":30}')

    # Select
    select_p = subparsers.add_parser('select', help='Query table')
    select_p.add_argument('table')
    select_p.add_argument('--where', help='WHERE clause, use? for params')
    select_p.add_argument('--params', nargs='*', help='WHERE params')
    select_p.add_argument('--limit', type=int)
    select_p.add_argument('--order', help='ORDER BY clause')

    # Update
    update_p = subparsers.add_parser('update', help='Update rows')
    update_p.add_argument('table')
    update_p.add_argument('data', help='JSON: {"age":31}')
    update_p.add_argument('--where', required=True, help='WHERE clause')
    update_p.add_argument('--params', nargs='*')
    update_p.add_argument('--execute', action='store_true')

    # Delete
    delete_p = subparsers.add_parser('delete', help='Delete rows')
    delete_p.add_argument('table')
    delete_p.add_argument('--where', required=True, help='WHERE clause')
    delete_p.add_argument('--params', nargs='*')
    delete_p.add_argument('--execute', action='store_true')

    # Export/Import
    export_p = subparsers.add_parser('export', help='Export table')
    export_p.add_argument('table')
    export_p.add_argument('file')
    export_p.add_argument('--format', choices=['csv', 'json'], default='csv')

    import_p = subparsers.add_parser('import', help='Import CSV to table')
    import_p.add_argument('table')
    import_p.add_argument('file')

    # Raw SQL
    sql_p = subparsers.add_parser('sql', help='Execute raw SQL')
    sql_p.add_argument('query')
    sql_p.add_argument('--params', nargs='*')

    args = parser.parse_args()
    db = SQLiteManager(args.database)
    db.connect()

    try:
        if args.command == 'tables':
            tables = db.list_tables()
            print("Tables:" if tables else "No tables found")
            for t in tables:
                print(f"- {t}")

        elif args.command == 'describe':
            db.describe_table(args.table)

        elif args.command == 'create':
            cols = []
            for col_def in args.columns:
                parts = col_def.split(':')
                cols.append((parts[0], parts[1], parts[2] if len(parts) > 2 else ''))
            db.create_table(args.table, cols)

        elif args.command == 'insert':
            data = json.loads(args.data)
            db.insert(args.table, data)

        elif args.command == 'select':
            where = {'clause': args.where, 'params': args.params} if args.where else None
            rows = db.select(args.table, where=where, order_by=args.order, limit=args.limit)
            db.print_table(rows)

        elif args.command == 'update':
            data = json.loads(args.data)
            where = {'clause': args.where, 'params': args.params}
            db.update(args.table, data, where, args.execute)

        elif args.command == 'delete':
            where = {'clause': args.where, 'params': args.params}
            db.delete(args.table, where, args.execute)

        elif args.command == 'export':
            if args.format == 'csv':
                db.export_csv(args.table, args.file)
            else:
                db.export_json(args.table, args.file)

        elif args.command == 'import':
            db.import_csv(args.table, args.file)

        elif args.command == 'sql':
            result = db.execute_raw(args.query, args.params)
            if isinstance(result, list):
                db.print_table(result)
            else:
                print(f"Rows affected: {result}")

    except Exception as e:
        print(f"Error: {e}")
    finally:
        db.close()

if __name__ == '__main__':
    main()