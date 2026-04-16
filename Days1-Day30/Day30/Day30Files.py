#!/usr/bin/env python3
"""
Day 30: Deployment & Tooling — The Capstone

Focus: Take everything from Day 1-29 and ship it. This single file scaffolds a
production-ready Python project with Docker, CI, tests, linting, and packaging.

Run: python Day30.py ship <project_name>
Then: cd <project_name> && make run

What it generates:
1. pyproject.toml — modern packaging, deps, ruff, pytest, mypy config
2. Dockerfile — multi-stage, non-root, optimized layers
3. docker-compose.yml — app + postgres + redis
4. Makefile — dev workflow: run, test, lint, format, build
5..github/workflows/ci.yml — test on push, build image on tag
6..dockerignore +.gitignore
7. src/<name>/ — FastAPI app from Day28, DB from Day27
8. tests/ — pytest + TestClient
9. README.md — how to use it

Requires: Python 3.10+ stdlib only. No deps to run the generator.
Generated project needs: docker, make
"""
from __future__ import annotations
import argparse
import os
import stat
import sys
import textwrap
from pathlib import Path

# ---------------------------------------------------------------------------
# TEMPLATES: Each file we generate. Keeping them here makes this 1-file.
# ---------------------------------------------------------------------------

PYPROJECT_TMPL = """\
[build-system]
requires = ["setuptools>=61.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "{name}"
version = "0.1.0"
description = "Day30 shipped app"
readme = "README.md"
requires-python = ">=3.10"
dependencies = [
    "fastapi>=0.110",
    "uvicorn[standard]>=0.25",
    "sqlalchemy>=2.0",
    "pydantic[email]>=2.6",
    "python-jose[cryptography]>=3.3",
    "passlib[bcrypt]>=1.7",
]

[project.optional-dependencies]
dev = ["pytest>=8", "ruff>=0.3", "mypy>=1.8", "httpx>=0.27", "types-passlib"]

[project.scripts]
{name} = "{name}.main:app"

[tool.setuptools.packages.find]
where = ["src"]

[tool.ruff]
line-length = 100
target-version = "py310"
lint.select = ["E", "F", "I", "N", "W", "UP", "B", "A", "C4", "SIM"]
lint.ignore = ["E501"] # line length handled by formatter

[tool.ruff.format]
quote-style = "double"

[tool.mypy]
python_version = "3.10"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true
exclude = ["tests/"]

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-ra -q --strict-markers"
"""

DOCKERFILE_TMPL = """\
# Stage 1: build deps as wheels
FROM python:3.11-slim as builder
WORKDIR /app
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_CACHE_DIR=1
COPY pyproject.toml.
RUN python -m pip install --upgrade pip && \\
    python -m pip wheel --wheel-dir /wheels.

# Stage 2: runtime
FROM python:3.11-slim
WORKDIR /app
# Create non-root user. 65532 is common 'nonroot' UID.
RUN addgroup --gid 65532 nonroot && adduser --uid 65532 --gid 65532 --disabled-password nonroot
COPY --from=builder /wheels /wheels
RUN pip install --no-index --find-links=/wheels /wheels/* && rm -rf /wheels
COPY src./src
USER nonroot
EXPOSE 8000
# uvicorn with multiple workers. Gunicorn not needed with uvicorn workers.
CMD ["uvicorn", "{name}.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
"""

COMPOSE_TMPL = """\
services:
  app:
    build:.
    ports: ["8000:8000"]
    environment:
      DATABASE_URL: postgresql://postgres:postgres@db:5432/{name}
      SECRET_KEY: change-me-in-prod
    depends_on:
      db:
        condition: service_healthy
    restart: unless-stopped

  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: {name}
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
    volumes: [dbdata:/var/lib/postgresql/data]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      timeout: 5s
      retries: 5
    ports: ["5432:5432"]

  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]

volumes:
  dbdata:
"""

MAKEFILE_TMPL = """\
.PHONY: run test lint fmt build up down ci

APP := {name}

run: ## Run dev server with reload
	uvicorn $(APP).main:app --reload --port 8000

test: ## Run pytest
	pytest

lint: ## Lint + typecheck
	ruff check src tests
	mypy src

fmt: ## Format code
	ruff format src tests
	ruff check --fix src tests

build: ## Build docker image
	docker build -t $(APP):latest.

up: ## Start docker-compose
	docker compose up --build

down: ## Stop docker-compose
	docker compose down -v

ci: lint test build ## Run full CI locally
	@echo "CI passed"

help: ## Show help
	@grep -E '^[a-zA-Z_-]+:.*?##.*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {{FS = ":.*?## "}}; {{printf "\\\\033[36m%-15s\\\\033[0m %s\\\\n", $$1, $$2}}'
"""

CI_YML_TMPL = """\
name: CI
on:
  push:
    branches: [main]
  pull_request:
  release:
    types: [published]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {{python-version: "3.11"}}
      - run: pip install.[dev]
      - run: ruff check src tests
      - run: mypy src
      - run: pytest

  build:
    needs: test
    runs-on: ubuntu-latest
    if: github.event_name == 'release'
    permissions:
      contents: read
      packages: write
    steps:
      - uses: actions/checkout@v4
      - uses: docker/login-action@v3
        with:
          registry: ghcr.io
          username: ${{{{ github.actor }}}}
          password: ${{{{ secrets.GITHUB_TOKEN }}}}
      - uses: docker/build-push-action@v5
        with:
          context:.
          push: true
          tags: ghcr.io/${{{{ github.repository }}}}:${{{{ github.ref_name }}}}
"""

GITIGNORE_TMPL = """\
__pycache__/
*.pyc
*.pyo
*.pyd
.Python
env/
venv/
.venv/
dist/
build/
*.egg-info/
.pytest_cache/
.ruff_cache/
.mypy_cache/
.coverage
.env
.DS_Store
db.sqlite3
"""

DOCKERIGNORE_TMPL = """\
.git
.github
.pytest_cache
.ruff_cache
.mypy_cache
tests
venv
.env
*.md
"""

MAIN_PY_TMPL = """\
from __future__ import annotations
import os
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr
from sqlalchemy import ForeignKey, String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker, Session

# Config from env. Docker Compose sets DATABASE_URL.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./{name}.db")
SECRET_KEY = os.getenv("SECRET_KEY", "change-me")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# DB
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))

class Item(Base):
    __tablename__ = "items"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    owner: Mapped["User"] = relationship()

# Schemas
class UserCreate(BaseModel):
    email: EmailStr
    password: str

class UserRead(BaseModel):
    id: int
    email: EmailStr
    class Config:
        from_attributes = True

class ItemCreate(BaseModel):
    title: str

class ItemRead(ItemCreate):
    id: int
    owner_id: int
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

# Security
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_user(db: Session, email: str) -> User | None:
    return db.execute(select(User).where(User.email == email)).scalar_one_or_none()

def create_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[Session, Depends(get_db)]
) -> User:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str | None = payload.get("sub")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    user = get_user(db, email)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

# App
@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(title="{name}", lifespan=lifespan)

@app.post("/register", response_model=UserRead, status_code=201)
def register(u: UserCreate, db: Session = Depends(get_db)):
    if get_user(db, u.email):
        raise HTTPException(400, "Email exists")
    user = User(email=u.email, hashed_password=pwd_context.hash(u.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@app.post("/token", response_model=Token)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = get_user(db, form.username)
    if not user or not pwd_context.verify(form.password, user.hashed_password):
        raise HTTPException(401, "Bad credentials")
    return {{"access_token": create_token({{"sub": user.email}}), "token_type": "bearer"}}

@app.post("/items", response_model=ItemRead, status_code=201)
def create_item(
    item: ItemCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    db_item = Item(**item.model_dump(), owner_id=user.id)
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item

@app.get("/items", response_model=list[ItemRead])
def list_items(db: Session = Depends(get_db)):
    return db.execute(select(Item)).scalars().all()

@app.get("/health")
def health():
    return {{"status": "ok"}}
"""

TEST_PY_TMPL = """\
from fastapi.testclient import TestClient
from {name}.main import app

client = TestClient(app)

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

def test_register_and_login():
    r = client.post("/register", json={{"email": "a@b.c", "password": "123456"}})
    assert r.status_code == 201
    r = client.post("/token", data={{"username": "a@b.c", "password": "123456"}})
    assert r.status_code == 200
    token = r.json()["access_token"]
    r = client.post("/items", json={{"title": "test"}}, headers={{"Authorization": f"Bearer {{token}}"}})
    assert r.status_code == 201
"""

README_TMPL = """\
# {name}

Generated by Day30.py. Production-ready FastAPI template.

## Dev
```bash
python -m venv.venv && source.venv/bin/activate
pip install -e.[dev]
make run