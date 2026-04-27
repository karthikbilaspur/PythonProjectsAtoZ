#!/usr/bin/env python3
"""
SQLite CRUD App with argparse CLI
Table: users (id, name, email, age, created_at)

Commands:
  create <name> <email> <age>
  read [--id ID | --all]
  update <id> --name NAME --email EMAIL --age AGE
  delete <id>
  list
  reset-db
"""

import sqlite3
import argparse
import sys
from datetime import datetime
from pathlib import Path

DB_FILE = Path(__file__).parent / "crud_app.db"

def get_connection():
    """Create database connection and ensure table exists"""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row  # Access columns by name
    create_table(conn)
    return conn

def create_table(conn):
    """Create users table if it doesn't exist"""
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            age INTEGER,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()

def create_user(name, email, age):
    """Create: Insert new user"""
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO users (name, email, age, created_at) VALUES (?, ?, ?, ?)",
                (name, email, age, datetime.now().isoformat())
            )
            conn.commit()
            print(f"✓ Created user with id: {cursor.lastrowid}")
            print(f"  Name: {name}, Email: {email}, Age: {age}")
    except sqlite3.IntegrityError:
        print(f"✗ Error: Email '{email}' already exists")
        sys.exit(1)
    except Exception as e:
        print(f"✗ Error creating user: {e}")
        sys.exit(1)

def read_users(user_id=None, show_all=False):
    """Read: Fetch one user by ID or all users"""
    with get_connection() as conn:
        cursor = conn.cursor()
        
        if show_all or user_id is None:
            cursor.execute("SELECT * FROM users ORDER BY id")
            rows = cursor.fetchall()
            if not rows:
                print("No users found")
                return
            print(f"{'ID':<4} {'Name':<20} {'Email':<30} {'Age':<5} {'Created At'}")
            print("-" * 85)
            for row in rows:
                print(f"{row['id']:<4} {row['name']:<20} {row['email']:<30} {row['age']:<5} {row['created_at']}")
        else:
            cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
            row = cursor.fetchone()
            if row:
                print(f"ID: {row['id']}")
                print(f"Name: {row['name']}")
                print(f"Email: {row['email']}")
                print(f"Age: {row['age']}")
                print(f"Created: {row['created_at']}")
            else:
                print(f"✗ User with id {user_id} not found")
                sys.exit(1)

def update_user(user_id, name=None, email=None, age=None):
    """Update: Modify existing user fields"""
    if not any([name, email, age]):
        print("✗ Error: Provide at least one field to update: --name, --email, --age")
        sys.exit(1)
    
    fields = []
    values = []
    
    if name is not None:
        fields.append("name = ?")
        values.append(name)
    if email is not None:
        fields.append("email = ?")
        values.append(email)
    if age is not None:
        fields.append("age = ?")
        values.append(age)
    
    values.append(user_id)
    
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            query = f"UPDATE users SET {', '.join(fields)} WHERE id = ?"
            cursor.execute(query, values)
            conn.commit()
            
            if cursor.rowcount == 0:
                print(f"✗ User with id {user_id} not found")
                sys.exit(1)
            else:
                print(f"✓ Updated user {user_id}")
                read_users(user_id=user_id)
    except sqlite3.IntegrityError:
        print(f"✗ Error: Email '{email}' already exists")
        sys.exit(1)

def delete_user(user_id):
    """Delete: Remove user by ID"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
        
        if cursor.rowcount == 0:
            print(f"✗ User with id {user_id} not found")
            sys.exit(1)
        else:
            print(f"✓ Deleted user {user_id}")

def reset_database():
    """Drop and recreate the users table"""
    confirm = input("This will delete ALL data. Type 'yes' to confirm: ")
    if confirm.lower() == 'yes':
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DROP TABLE IF EXISTS users")
            conn.commit()
        create_table(get_connection())
        print("✓ Database reset complete")
    else:
        print("Reset cancelled")

def main():
    parser = argparse.ArgumentParser(
        description="SQLite CRUD app for managing users",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Create
    create_parser = subparsers.add_parser("create", help="Create a new user")
    create_parser.add_argument("name", help="User's name")
    create_parser.add_argument("email", help="User's email")
    create_parser.add_argument("age", type=int, help="User's age")

    # Read
    read_parser = subparsers.add_parser("read", help="Read user(s)")
    read_parser.add_argument("--id", type=int, help="User ID to fetch")
    read_parser.add_argument("--all", action="store_true", help="Show all users")

    # Update
    update_parser = subparsers.add_parser("update", help="Update a user")
    update_parser.add_argument("id", type=int, help="User ID to update")
    update_parser.add_argument("--name", help="New name")
    update_parser.add_argument("--email", help="New email")
    update_parser.add_argument("--age", type=int, help="New age")

    # Delete
    delete_parser = subparsers.add_parser("delete", help="Delete a user")
    delete_parser.add_argument("id", type=int, help="User ID to delete")

    # List - alias for read --all
    subparsers.add_parser("list", help="List all users")

    # Reset
    subparsers.add_parser("reset-db", help="Reset database - deletes all data")

    args = parser.parse_args()

    if args.command == "create":
        create_user(args.name, args.email, args.age)
    elif args.command == "read":
        read_users(user_id=args.id, show_all=args.all)
    elif args.command == "update":
        update_user(args.id, args.name, args.email, args.age)
    elif args.command == "delete":
        delete_user(args.id)
    elif args.command == "list":
        read_users(show_all=True)
    elif args.command == "reset-db":
        reset_database()
    else:
        parser.print_help()

if __name__ == "__main__":
    main()