#!/usr/bin/env python3
"""
Day 28: Web APIs & FastAPI — Single File Production-Ready App

Focus: Expose your code via HTTP. Uses FastAPI + SQLAlchemy + Pydantic.
Covers: routing, validation, DB sessions, auth, deps, tests, error handling.

Run: python Day28.py
Docs: http://localhost:8000/docs
Test: python Day28.py test

Requires: pip install fastapi "uvicorn[standard]" sqlalchemy pydantic[email] python-jose[cryptography] passlib[bcrypt]
If deps missing, it prints install command and exits.

Concepts:
1. Pydantic schemas: request/response validation, separate from DB models
2. Dependency injection: Depends(get_db) for session per request
3. Auth: JWT token + password hashing, protected routes
4. SQLAlchemy 2.0: same models as Day27, reused here
5. Lifespan: create tables on startup
6. Error handling: HTTPException with proper status codes
7. TestClient: test your API without running server
8. BackgroundTasks: fire-and-forget work
9. CORS: so frontend can call you
10. Type hints everywhere: FastAPI uses them for docs + validation
"""
from __future__ import annotations
import os
import sys
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Annotated, Any

try:
    import uvicorn
    from fastapi import (
        BackgroundTasks, Depends, FastAPI, HTTPException, status, APIRouter
    )
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
    from fastapi.testclient import TestClient
    from jose import JWTError, jwt
    from passlib.context import CryptContext
    from pydantic import BaseModel, EmailStr, Field
    from sqlalchemy import ForeignKey, String, func, select
    from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
except ImportError as e:
    print("Missing deps. Install with:")
    print('pip install fastapi "uvicorn[standard]" sqlalchemy pydantic[email] python-jose[cryptography] passlib[bcrypt]')
    sys.exit(1)

# ---------------------------------------------------------------------------
# CONFIG: In real apps use env vars. Here we hardcode for single-file demo.
# ---------------------------------------------------------------------------
DB_URL = "sqlite:///./day28.db"
SECRET_KEY = "day28-secret-change-in-prod" # openssl rand -hex 32
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# ---------------------------------------------------------------------------
# DB: SQLAlchemy 2.0 models. Reused from Day27 but simpler.
# ---------------------------------------------------------------------------
engine = create_engine(DB_URL, connect_args={"check_same_thread": False}) # needed for sqlite + threads
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(default=True)
    posts: Mapped[list["Post"]] = relationship(back_populates="owner", cascade="all, delete-orphan")

class Post(Base):
    __tablename__ = "posts"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(String)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    owner: Mapped["User"] = relationship(back_populates="posts")

# ---------------------------------------------------------------------------
# SCHEMAS: Pydantic models. These are your API contract. Never expose DB models directly.
# Why? DB has hashed_password. API should never return it. Also allows versioning.
# ---------------------------------------------------------------------------
class PostBase(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body: str

class PostCreate(PostBase):
    pass

class PostRead(PostBase):
    id: int
    owner_id: int
    class Config:
        from_attributes = True # lets Pydantic read SQLAlchemy objects

class UserBase(BaseModel):
    email: EmailStr # EmailStr validates format

class UserCreate(UserBase):
    password: str = Field(min_length=6)

class UserRead(UserBase):
    id: int
    is_active: bool
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class TokenData(BaseModel):
    email: str | None = None

# ---------------------------------------------------------------------------
# SECURITY: Password hashing + JWT
# ---------------------------------------------------------------------------
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token") # tells FastAPI where clients get tokens

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

# ---------------------------------------------------------------------------
# DEPENDENCIES: FastAPI runs these per request. Most important pattern.
# ---------------------------------------------------------------------------
def get_db():
    """
    Yields a DB session per request and closes it after.
    Why? Sessions are not thread-safe. One per request prevents leaks.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_user_by_email(db: Session, email: str) -> User | None:
    return db.execute(select(User).where(User.email == email)).scalar_one_or_none()

def authenticate_user(db: Session, email: str, password: str) -> User | None:
    user = get_user_by_email(db, email)
    if not user or not verify_password(password, user.hashed_password):
        return None
    return user

async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[Session, Depends(get_db)]
) -> User:
    """
    Used on protected routes. Decodes JWT, loads user, 401 if invalid.
    Annotated + Depends = FastAPI magic. It wires everything.
    """
    cred_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str | None = payload.get("sub")
        if email is None:
            raise cred_exc
    except JWTError:
        raise cred_exc
    user = get_user_by_email(db, email)
    if user is None:
        raise cred_exc
    return user

async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)]
) -> User:
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

# ---------------------------------------------------------------------------
# LIFESPAN: Runs on startup/shutdown. Create tables here.
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine) # create tables if not exist
    print("DB ready")
    yield
    print("Shutdown")

# ---------------------------------------------------------------------------
# APP + ROUTERS
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Day28 API",
    description="Single-file FastAPI demo with auth + DB",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS: lets browser JS from other domains call you. Tighten allow_origins in prod.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

auth_router = APIRouter(tags=["auth"])
users_router = APIRouter(prefix="/users", tags=["users"])
posts_router = APIRouter(prefix="/posts", tags=["posts"])

@auth_router.post("/register", response_model=UserRead, status_code=201)
def register(user: UserCreate, db: Session = Depends(get_db)):
    """
    Create user. 400 if email exists. Never store plain password.
    """
    if get_user_by_email(db, user.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    db_user = User(email=user.email, hashed_password=get_password_hash(user.password))
    db.add(db_user)
    db.commit()
    db.refresh(db_user) # get DB-generated id
    return db_user

@auth_router.post("/token", response_model=Token)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """
    OAuth2 password flow. Client POSTs username+password, gets JWT.
    Use this token in Authorization: Bearer <token> header.
    """
    user = authenticate_user(db, form.username, form.password) # username field = email here
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(
        data={"sub": user.email},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    return {"access_token": access_token, "token_type": "bearer"}

@users_router.get("/me", response_model=UserRead)
def read_me(current_user: User = Depends(get_current_active_user)):
    """Return current logged-in user."""
    return current_user

@posts_router.post("", response_model=PostRead, status_code=201)
def create_post(
    post: PostCreate,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user),
):
    """
    Create post. Requires auth. Shows BackgroundTasks.
    BackgroundTasks run after response is sent. Good for emails, logs.
    """
    db_post = Post(**post.model_dump(), owner_id=user.id)
    db.add(db_post)
    db.commit()
    db.refresh(db_post)
    background.add_task(lambda: print(f"BG: User {user.email} created post {db_post.id}"))
    return db_post

@posts_router.get("", response_model=list[PostRead])
def list_posts(skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    """Public: list posts with pagination."""
    stmt = select(Post).offset(skip).limit(limit)
    return db.execute(stmt).scalars().all()

@posts_router.get("/{post_id}", response_model=PostRead)
def read_post(post_id: int, db: Session = Depends(get_db)):
    """Public: get one post. 404 if not found."""
    post = db.get(Post, post_id) # get by PK is optimized
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    return post

@posts_router.delete("/{post_id}", status_code=204)
def delete_post(
    post_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user),
):
    """Only owner can delete. 204 = No Content on success."""
    post = db.get(Post, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if post.owner_id!= user.id:
        raise HTTPException(status_code=403, detail="Not owner")
    db.delete(post)
    db.commit()
    return None

app.include_router(auth_router)
app.include_router(users_router)
app.include_router(posts_router)

# ---------------------------------------------------------------------------
# TESTS: Run with `python Day28.py test`. No pytest needed.
# ---------------------------------------------------------------------------
def run_tests():
    """Basic smoke tests using TestClient. Covers auth + CRUD flow."""
    client = TestClient(app)

    # 1. Register
    r = client.post("/register", json={"email": "test@a.com", "password": "secret123"})
    assert r.status_code == 201, r.text
    user_id = r.json()["id"]

    # 2. Login
    r = client.post("/token", data={"username": "test@a.com", "password": "secret123"})
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 3. Me
    r = client.get("/users/me", headers=headers)
    assert r.status_code == 200
    assert r.json()["email"] == "test@a.com"

    # 4. Create post
    r = client.post("/posts", json={"title": "Hi", "body": "Test"}, headers=headers)
    assert r.status_code == 201, r.text
    post_id = r.json()["id"]

    # 5. List posts
    r = client.get("/posts")
    assert r.status_code == 200
    assert len(r.json()) >= 1

    # 6. Delete post
    r = client.delete(f"/posts/{post_id}", headers=headers)
    assert r.status_code == 204

    print("All tests passed")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        run_tests()
    else:
        # Prod: use `uvicorn Day28:app --host 0.0.0.0 --port 8000`
        # Dev: reload=True restarts on file change
        uvicorn.run("Day28:app", host="127.0.0.1", port=8000, reload=True)
        