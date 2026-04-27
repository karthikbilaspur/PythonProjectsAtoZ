"""
155_graphql_api.py
GraphQL endpoint with Strawberry + FastAPI
Run: uvicorn 155_graphql_api:app --reload
GraphiQL: http://localhost:8000/graphql

pip install strawberry-graphql[fastapi] uvicorn
"""
import asyncio
from typing import List, Optional, AsyncGenerator
import strawberry
from strawberry.fastapi import GraphQLRouter
from strawberry.types import Info
from fastapi import FastAPI, Request, WebSocket, Depends
from fastapi.responses import HTMLResponse

# ==================== FAKE DB ====================
# In prod: use SQLAlchemy + DataLoader to avoid N+1
class BookDB:
    def __init__(self):
        self._books = [
            {"id": 1, "title": "Dune", "author_id": 1, "year": 1965},
            {"id": 2, "title": "1984", "author_id": 2, "year": 1949},
            {"id": 3, "title": "Foundation", "author_id": 3, "year": 1951},
        ]
        self._authors = [
            {"id": 1, "name": "Frank Herbert"},
            {"id": 2, "name": "George Orwell"},
            {"id": 3, "name": "Isaac Asimov"},
        ]
        self._next_book_id = 4

    def get_books(self, author_id: Optional[int] = None) -> List[dict]:
        if author_id:
            return [b for b in self._books if b["author_id"] == author_id]
        return self._books

    def get_book(self, book_id: int) -> Optional[dict]:
        return next((b for b in self._books if b["id"] == book_id), None)

    def get_author(self, author_id: int) -> Optional[dict]:
        return next((a for a in self._authors if a["id"] == author_id), None)

    def add_book(self, title: str, author_id: int, year: int) -> dict:
        if not self.get_author(author_id):
            raise ValueError(f"Author {author_id} not found")
        book = {"id": self._next_book_id, "title": title, "author_id": author_id, "year": year}
        self._books.append(book)
        self._next_book_id += 1
        return book

db = BookDB()

# ==================== GRAPHQL TYPES ====================
@strawberry.type
class Author:
    id: int
    name: str

    @strawberry.field
    def books(self, info: Info) -> List["Book"]:
        # Resolvers can be nested. This runs per author -> N+1 risk
        # In prod: use DataLoader to batch these
        book_dicts = db.get_books(authorHere’s `155_graphql_api.py` - GraphQL endpoint with Strawberry. Includes queries, mutations, and subscriptions. Runs on FastAPI.

### `155_graphql_api.py`

```python
"""
155_graphql_api.py
GraphQL API with Strawberry + FastAPI
Run: uvicorn 155_graphql_api:app --reload
GraphiQL: http://localhost:8000/graphql

pip install "strawberry-graphql[fastapi]" uvicorn
"""
import asyncio
from typing import List, Optional, AsyncGenerator
import strawberry
from strawberry.fastapi import GraphQLRouter
from strawberry.types import Info
from fastapi import FastAPI

# ==================== FAKE DB ====================
# In prod: use SQLAlchemy/Prisma. Dict for demo.
class PostDB:
    def __init__(self):
        self._posts = {
            1: {"id": 1, "title": "GraphQL Intro", "content": "What is GraphQL?", "author_id": 1, "likes": 5},
            2: {"id": 2, "title": "Strawberry", "content": "Python GraphQL lib", "author_id": 1, "likes": 10},
        }
        self._authors = {
            1: {"id": 1, "name": "Alice", "email": "alice@test.com"}
        }
        self._next_id = 3
        self._subscribers: List[asyncio.Queue] = []

    def get_all_posts(self):
        return list(self._posts.values())

    def get_post(self, post_id: int):
        return self._posts.get(post_id)

    def get_author(self, author_id: int):
        return self._authors.get(author_id)

    def create_post(self, title: str, content: str, author_id: int):
        post_id = self._next_id
        self._next_id += 1
        post = {"id": post_id, "title": title, "content": content, "author_id": author_id, "likes": 0}
        self._posts[post_id] = post
        # Notify subscribers
        for q in self._subscribers:
            q.put_nowait(post)
        return post

    def like_post(self, post_id: int) -> Optional[dict]:
        if post_id in self._posts:
            self._posts[post_id]["likes"] += 1
            return self._posts[post_id]
        return None

    def subscribe(self) -> asyncio.Queue:
        q = asyncio.Queue()
        self._subscribers.append(q)
        return q

    def unsubscribe(self, q: asyncio.Queue):
        self._subscribers.remove(q)

db = PostDB()

# ==================== GRAPHQL TYPES ====================
@strawberry.type
class Author:
    id: int
    name: str
    email: str

@strawberry.type
class Post:
    id: int
    title: str
    content: str
    likes: int

    @strawberry.field
    def author(self, info: Info) -> Optional[Author]:
        # Resolver: fetch author for this post. N+1 solved with DataLoader in prod
        author_data = db.get_author(self.author_id) # type: ignore
        return Author(**author_data) if author_data else None

# ==================== INPUT TYPES ====================
@strawberry.input
class CreatePostInput:
    title: str
    content: str
    author_id: int = 1 # default to Alice for demo

# ==================== QUERY ====================
@strawberry.type
class Query:
    @strawberry.field
    def posts(self) -> List[Post]:
        """Get all posts"""
        return [Post(**p) for p in db.get_all_posts()]

    @strawberry.field
    def post(self, id: int) -> Optional[Post]:
        """Get post by ID"""
        p = db.get_post(id)
        return Post(**p) if p else None

    @strawberry.field
    def author(self, id: int) -> Optional[Author]:
        """Get author by ID"""
        a = db.get_author(id)
        return Author(**a) if a else None

# ==================== MUTATION ====================
@strawberry.type
class Mutation:
    @strawberry.mutation
    def create_post(self, input: CreatePostInput) -> Post:
        """Create new post"""
        post_data = db.create_post(input.title, input.content, input.author_id)
        return Post(**post_data)

    @strawberry.mutation
    def like_post(self, id: int) -> Optional[Post]:
        """Increment likes on a post"""
        post_data = db.like_post(id)
        return Post(**post_data) if post_data else None

# ==================== SUBSCRIPTION ====================
@strawberry.type
class Subscription:
    @strawberry.subscription
    async def post_created(self) -> AsyncGenerator[Post, None]:
        """Subscribe to new posts. Test in GraphiQL with 2 tabs."""
        queue = db.subscribe()
        try:
            while True:
                post_data = await queue.get()
                yield Post(**post_data)
        finally:
            db.unsubscribe(queue)

# ==================== APP ====================
schema = strawberry.Schema(query=Query, mutation=Mutation, subscription=Subscription)
graphql_app = GraphQLRouter(schema)

app = FastAPI(title="Strawberry GraphQL API")
app.include_router(graphql_app, prefix="/graphql")

@app.get("/")
async def root():
    return {"message": "Go to /graphql for GraphiQL"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("155_graphql_api:app", host="0.0.0.0", port=8000, reload=True)