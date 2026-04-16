# What it does: Pre-fill function args with functools.partial.

#!/usr/bin/env python3
from functools import partial

def connect(host, port, user, password):
    print(f"Connecting {user}@{host}:{port} with pwd len {len(password)}")

def main():
    # Pre-configure for production
    prod_connect = partial(connect, host="prod.db", port=5432)
    prod_connect(user="admin", password="secret123")
    prod_connect(user="reader", password="readonly")

if __name__ == "__main__":
    main()