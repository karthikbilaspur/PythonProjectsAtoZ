"""
183_custom_orm.py - Mini-SQLAlchemy: query builder + lazy loading

Features: Model base class, Field descriptors, Session, Query builder,
lazy OneToMany via Relationship. Uses sqlite3.
Run: python 183_custom_orm.py
"""
import sqlite3
from typing import Type, Any, List, Dict, Optional

_conn = sqlite3.connect(":memory:")
_conn.row_factory = sqlite3.Row
_cursor = _conn.cursor()

class Field:
    """Descriptor for table columns. Stores name + type for CREATE TABLE."""
    def __init__(self, ftype: str, primary_key=False):
        self.ftype = ftype
        self.primary_key = primary_key
        self.name = None

    def __set_name__(self, owner, name):
        self.name = name

class Relationship:
    """Lazy OneToMany. Loads when accessed: user.posts"""
    def __init__(self, model: str, foreign_key: str):
        self.model_name = model # target model class name
        self.fk = foreign_key # foreign key field on target
        self.name = None

    def __set_name__(self, owner, name):
        self.name = name

    def __get__(self, instance, owner):
        if instance is None: return self
        # Lazy load: query target table where fk = instance.id
        target_cls = _registry[self.model_name]
        query = Query(target_cls).filter(**{self.fk: instance.id})
        return query.all()

class ModelMeta(type):
    """Metaclass collects Fields + creates table on class definition."""
    def __new__(cls, name, bases, attrs):
        if name == "Model": # base class itself
            return super().__new__(cls, name, bases, attrs)

        fields = {k: v for k, v in attrs.items() if isinstance(v, Field)}
        attrs['_fields'] = fields
        attrs['_table'] = name.lower()

        # Create table
        cols = []
        for fname, field in fields.items():
            col = f"{fname} {field.ftype}"
            if field.primary_key: col += " PRIMARY KEY"
            cols.append(col)
        _cursor.execute(f"CREATE TABLE IF NOT EXISTS {attrs['_table']} ({','.join(cols)})")
        _conn.commit()

        new_cls = super().__new__(cls, name, bases, attrs)
        _registry[name] = new_cls
        return new_cls

class Model(metaclass=ModelMeta):
    """Base model. Supports.save() and lazy relationships."""
    id = Field("INTEGER", primary_key=True)

    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)

    def save(self):
        """INSERT or UPDATE based on id presence."""
        data = {f: getattr(self, f, None) for f in self._fields if f!= 'id'}
        if getattr(self, 'id', None) is None:
            cols = ','.join(data.keys())
            vals = ','.join('?' for _ in data)
            _cursor.execute(f"INSERT INTO {self._table} ({cols}) VALUES ({vals})", tuple(data.values()))
            self.id = _cursor.lastrowid
        else:
            sets = ','.join(f"{k}=?" for k in data)
            _cursor.execute(f"UPDATE {self._table} SET {sets} WHERE id=?", (*data.values(), self.id))
        _conn.commit()
        return self

    @classmethod
    def query(cls):
        return Query(cls)

class Query:
    """Query builder: filter, limit, all, first. Lazy until.all()/.first()"""
    def __init__(self, model: Type[Model]):
        self.model = model
        self._where: Dict[str, Any] = {}
        self._limit: Optional[int] = None

    def filter(self, **kwargs):
        self._where.update(kwargs)
        return self

    def limit(self, n: int):
        self._limit = n
        return self

    def _build_sql(self):
        sql = f"SELECT * FROM {self.model._table}"
        params = []
        if self._where:
            conds = [f"{k}=?" for k in self._where]
            sql += " WHERE " + " AND ".join(conds)
            params = list(self._where.values())
        if self._limit: sql += f" LIMIT {self._limit}"
        return sql, params

    def all(self) -> List[Model]:
        sql, params = self._build_sql()
        rows = _cursor.execute(sql, params).fetchall()
        return [self.model(**dict(row)) for row in rows]

    def first(self) -> Optional[Model]:
        self.limit(1)
        res = self.all()
        return res[0] if res else None

class Session:
    """Unit of work. For now just a namespace for.query()"""
    @staticmethod
    def query(model: Type[Model]): return Query(model)
    @staticmethod
    def commit(): _conn.commit()

# Global model registry for Relationship lookup
_registry: Dict[str, Type[Model]] = {}

# --- Example Models ---
class User(Model):
    name = Field("TEXT")
    posts = Relationship("Post", "user_id") # lazy loaded

class Post(Model):
    title = Field("TEXT")
    user_id = Field("INTEGER")

# --- Demo ---
if __name__ == "__main__":
    # Create
    u1 = User(name="Alice").save()
    Post(title="Hello Raft", user_id=u1.id).save()
    Post(title="Hello OTel", user_id=u1.id).save()

    # Query builder: filter + first
    user = Session.query(User).filter(name="Alice").first()
    print(f"Found: {user.name}, id={user.id}")

    # Lazy loading: posts loaded only when accessed
    print("Posts:")
    for post in user.posts: # triggers SELECT on Post where user_id=1
        print(f" - {post.title}")

    # Chain filters
    post = Post.query().filter(user_id=u1.id, title="Hello Raft").first()
    print(f"Query result: {post.title}, id={post.id}")