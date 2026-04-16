#!/usr/bin/env python3
"""
Day 27: Databases & ORMs - Elaborated

Goal: Go from zero to “I can safely store and query data in production” in one file.
We show 3 layers: sqlite3 stdlib, SQLAlchemy ORM, Async SQLAlchemy.
Each layer builds on the last. Run it, read the prints, break it on purpose.

Run: python Day27.py
Optional deps: pip install sqlalchemy aiosqlite
Check your work: sqlite3 day27.db ".tables" ".schema users"
"""
from __future__ import annotations
import asyncio
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Generator

DB_PATH = Path("day27.db")
if DB_PATH.exists():
    DB_PATH.unlink() # fresh DB each run so the demo is idempotent

print("=== Day 27: Databases & ORMs — Elaborated ===")

# ---------------------------------------------------------------------------
# LAYER 1: sqlite3 stdlib — Zero dependencies, full control
# Use this when you want 1 file, no install, or embedding in apps like Firefox.
# ---------------------------------------------------------------------------
print("\n[1] sqlite3 stdlib: schema, CRUD, transactions, safety")

@contextmanager
def get_conn() -> Generator[sqlite3.Connection, None, None]:
    """
    Why a context manager?
    1. Guarantees conn.close() even on exception
    2. Lets us commit/rollback in one place
    3. row_factory = Row gives dict-like rows: row['name'] vs row[0]
    """
    conn = sqlite3.connect(DB_PATH, isolation_level=None) # autocommit off, we control it
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON") # SQLite ignores FKs unless you ask
    try:
        conn.execute("BEGIN") # explicit transaction start
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

with get_conn() as conn:
    # SCHEMA: types are flexible in SQLite, but constraints matter
    conn.execute("""
        CREATE TABLE users(
            id INTEGER PRIMARY KEY, -- autoincrements automatically
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL, -- UNIQUE gives you free duplicate check
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE posts(
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL CHECK(length(title) > 0), -- CHECK prevents empty titles
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)
    # INDEX: without this, "WHERE user_id=?" scans whole table. O(N) -> O(log N)
    conn.execute("CREATE INDEX idx_posts_user_id ON posts(user_id)")

    # INSERT: Always use? placeholders. Never f-strings. Prevents SQL injection.
    users = [("Ash", "ash@k.com"), ("Misty", "misty@k.com")]
    conn.executemany("INSERT INTO users(name, email) VALUES (?,?)", users)

    # Get last inserted id safely
    ash_id = conn.execute("SELECT id FROM users WHERE name=?", ("Ash",)).fetchone()["id"]
    conn.executemany(
        "INSERT INTO posts(user_id, title) VALUES (?,?)",
        [(ash_id, "First Post"), (ash_id, "Second Post")]
    )

    # SELECT with JOIN: the reason we use relational DBs
    rows = conn.execute("""
        SELECT u.name, p.title, p.id as post_id
        FROM users u JOIN posts p ON p.user_id = u.id
        WHERE u.name =?
        ORDER BY p.id
    """, ("Ash",)).fetchall()
    print("sqlite3 JOIN result:", [dict(r) for r in rows])
    # Output: [{'name': 'Ash', 'title': 'First Post', 'post_id': 1}, {...}]

    # TRANSACTION TEST: rollback undoes everything in the block
    try:
        with conn: # sqlite3.Connection supports context mgr: auto BEGIN/COMMIT
            conn.execute("UPDATE users SET email=? WHERE id=?", ("oops", ash_id))
            conn.execute("INSERT INTO posts(user_id, title) VALUES (?,?)", (ash_id, ""))
            # This violates CHECK(length(title)>0), so entire block rolls back
    except sqlite3.IntegrityError as e:
        print("Rollback worked. Email still:",
              conn.execute("SELECT email FROM users WHERE id=?", (ash_id,)).fetchone()["email"])
        print("Cause:", e)

# GOTCHAS for sqlite3:
# 1. Foreign keys are OFF by default. You must PRAGMA foreign_keys = ON per connection.
# 2. Types are advisory. You can insert 'abc' into INTEGER. Use CHECK or validate in Python.
# 3. Concurrent writes: SQLite locks whole DB. Fine for reads, bad for heavy writes.

# ---------------------------------------------------------------------------
# LAYER 2: SQLAlchemy 2.0 ORM — Productivity + safety for complex apps
# Use this when you have >3 tables, relations, or need to swap DBs later.
# ---------------------------------------------------------------------------
try:
    from sqlalchemy import create_engine, select, func, ForeignKey, String, Integer
    from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker
    HAS_SA = True
except ImportError:
    HAS_SA = False

if HAS_SA:
    print("\n[2] SQLAlchemy 2.0 ORM: models, sessions, relationships, bulk")

    engine = create_engine(f"sqlite:///{DB_PATH}", echo=False, future=True)
    # echo=True prints all SQL. Turn it on when debugging N+1 queries.

    class Base(DeclarativeBase):
        """Base for all models. Gives them metadata.create_all() later."""
        pass

    class User(Base):
        __tablename__ = "users_sa" # separate table so we don't clash with sqlite3 demo
        id: Mapped[int] = mapped_column(primary_key=True)
        name: Mapped[str] = mapped_column(String(50), index=True) # index=True for WHERE name=?
        email: Mapped[str] = mapped_column(String(100), unique=True)
        # relationship: lets you do user.posts.append(Post(...)) in Python
        # back_populates ties it to Post.user. cascade deletes posts if user deleted.
        posts: Mapped[list["Post"]] = relationship(back_populates="user", cascade="all, delete-orphan")

        def __repr__(self) -> str:
            return f"User(id={self.id}, name={self.name!r})"

    class Post(Base):
        __tablename__ = "posts_sa"
        id: Mapped[int] = mapped_column(primary_key=True)
        user_id: Mapped[int] = mapped_column(ForeignKey("users_sa.id", ondelete="CASCADE"))
        title: Mapped[str] = mapped_column(String(200))
        user: Mapped["User"] = relationship(back_populates="posts")

    Base.metadata.create_all(engine) # Issues CREATE TABLE if not exists

    Session = sessionmaker(bind=engine, expire_on_commit=False)
    # expire_on_commit=False: lets you access u.name after commit without SELECT.
    # Tradeoff: stale data risk if another process changed it. Default True is safer.

    with Session() as s:
        # CREATE
        u1 = User(name="Brock", email="brock@k.com")
        u2 = User(name="Gary", email="gary@k.com")
        s.add_all([u1, u2])
        s.flush() # flush assigns u1.id without committing transaction yet

        # RELATIONSHIP: just append Python objects. SQLAlchemy handles FKs.
        u1.posts.extend([Post(title="Brock Post 1"), Post(title="Brock Post 2")])
        s.commit() # now everything is in DB

        # READ with JOIN. This is 1 query, not N+1.
        stmt = select(User.name, Post.title).join(User.posts).where(User.name == "Brock")
        print("ORM join:", s.execute(stmt).all())

        # UPDATE
        s.query(User).filter_by(name="Gary").update({"email": "g@gary.oak"})
        s.commit()

        # BULK INSERT: 100x faster than loop of s.add() for large data
        s.bulk_insert_mappings(Post, [
            {"user_id": u2.id, "title": f"Gary P{i}"} for i in range(1, 4)
        ])
        s.commit()

        # AGGREGATE: COUNT posts per user
        stmt = select(User.name, func.count(Post.id).label("n_posts")) \
              .join(User.posts, isouter=True).group_by(User.id)
        print("Posts per user:", s.execute(stmt).all())
        # Output: [('Brock', 2), ('Gary', 3)]

        # DELETE with cascade
        s.delete(u1)
        s.commit()
        remaining = s.execute(select(func.count()).select_from(Post)).scalar_one()
        print("After deleting Brock, posts left:", remaining) # 3, Gary's only

    # GOTCHAS for SQLAlchemy:
    # 1. N+1 query: for u in s.query(User): print(u.posts) runs 1+N SELECTs. Fix: joinedload.
    # 2. Session is not thread-safe. One Session per thread/request.
    # 3. Don't pass ORM objects across threads without detaching.

else:
    print("\n[2] SQLAlchemy not installed. pip install sqlalchemy to see ORM demo")

# ---------------------------------------------------------------------------
# LAYER 3: Async — For FastAPI, aiohttp, or high-concurrency apps
# Same ORM models, but non-blocking IO. Critical when DB is not local.
# ---------------------------------------------------------------------------
async def async_demo():
    try:
        from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
    except ImportError:
        print("\n[3] Async: pip install 'sqlalchemy[asyncio]' aiosqlite to enable")
        return

    print("\n[3] Async SQLAlchemy")
    aengine = create_async_engine(f"sqlite+aiosqlite:///{DB_PATH}")
    ASession = async_sessionmaker(aengine, expire_on_commit=False)

    if not HAS_SA:
        print("Need ORM models from Layer 2. Skipping queries.")
        await aengine.dispose()
        return

    async with ASession() as s:
        # All calls are awaitable. No threadpool blocking.
        res = await s.execute(select(User.name).order_by(User.id))
        print("Async users:", res.scalars().all())

        # Async relationships need selectinload to avoid lazy-load errors
        from sqlalchemy.orm import selectinload
        stmt = select(User).options(selectinload(User.posts))
        users = (await s.execute(stmt)).scalars().all()
        for u in users:
            print(f"{u.name} has {len(u.posts)} posts")

    await aengine.dispose()

# ASYNC GOTCHAS:
# 1. Can't use lazy loading. Use selectinload/joinedload or you get MissingGreenlet.
# 2. sqlite+aiosqlite still locks on writes. Use Postgres for real concurrency.
# 3. Mixing sync and async engines on same file = deadlock. Pick one.

if __name__ == "__main__":
    if HAS_SA:
        asyncio.run(async_demo())
    print("\nDone. Inspect DB with: sqlite3 day27.db '.tables' '.schema users_sa'")
    print("\nKey takeaway: start with sqlite3, move to ORM when joins/forms get messy,")
    print("go async when your web framework is async or DB is over network.")
    