"""
154_jwt_auth_api.py
Secure FastAPI with JWT + bcrypt
Run: uvicorn 154_jwt_auth_api:app --reload
Docs: http://localhost:8000/docs

pip install fastapi "uvicorn[standard]" python-jose[cryptography] passlib[bcrypt] python-multipart
"""
import os
from datetime import datetime, timedelta, timezone
from typing import Annotated, Any, Dict, Optional

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr, Field

# ==================== CONFIG ====================
# In prod: load from env vars. Never hardcode secrets.
SECRET_KEY = os.getenv("JWT_SECRET", "change-me-in-prod-32-char-min")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_DAYS = 7

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login") # points to login endpoint

app = FastAPI(title="JWT Auth API")

# ==================== FAKE DB ====================
# Replace with real Postgres/SQLAlchemy. Using dict for demo.
class UserInDB(BaseModel):
    id: int
    username: str
    email: EmailStr
    hashed_password: str
    disabled: bool = False

fake_users_db: Dict[str, UserInDB] = {}

# ==================== SCHEMAS ====================
class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=8)

class UserPublic(BaseModel):
    id: int
    username: str
    email: EmailStr
    disabled: bool

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class TokenData(BaseModel):
    username: Optional[str] = None

class RefreshRequest(BaseModel):
    refresh_token: str

# ==================== UTILS ====================
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def get_user(username: str) -> Optional[UserInDB]:
    return fake_users_db.get(username)

def authenticate_user(username: str, password: str) -> Optional[UserInDB]:
    user = get_user(username)
    if not user:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user

def create_token(data: Dict[str, Any], expires_delta: timedelta) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + expires_delta
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def create_access_token(username: str) -> str:
    return create_token(
        {"sub": username, "type": "access"},
        timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )

def create_refresh_token(username: str) -> str:
    return create_token(
        {"sub": username, "type": "refresh"},
        timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
    )

# ==================== DEPENDENCIES ====================
async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> UserInDB:
    """Dependency: decode JWT and return current user. Used to protect routes."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: Optional[str] = payload.get("sub")
        token_type: Optional[str] = payload.get("type")
        if username is None or token_type!= "access":
            raise credentials_exception
        token_data = TokenData(username=username)
    except JWTError:
        raise credentials_exception

    user = get_user(token_data.username) if token_data.username else None
    if user is None:
        raise credentials_exception
    return user

async def get_current_active_user(
    current_user: Annotated[UserInDB, Depends(get_current_user)]
) -> UserInDB:
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

# ==================== ROUTES ====================
@app.post("/auth/register", response_model=UserPublic, status_code=201)
async def register(user: UserCreate) -> UserPublic:
    """Register new user. Hash password with bcrypt."""
    if get_user(user.username):
        raise HTTPException(status_code=400, detail="Username already registered")
    if any(u.email == user.email for u in fake_users_db.values()):
        raise HTTPException(status_code=400, detail="Email already registered")

    user_id = len(fake_users_db) + 1
    hashed_pw = get_password_hash(user.password)
    db_user = UserInDB(
        id=user_id,
        username=user.username,
        email=user.email,
        hashed_password=hashed_pw,
    )
    fake_users_db[user.username] = db_user
    return UserPublic(**db_user.model_dump())

@app.post("/auth/login", response_model=Token)
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]) -> Token:
    """
    OAuth2 password flow. Use username+password in form data.
    Returns access + refresh tokens.
    """
    user = authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(user.username)
    refresh_token = create_refresh_token(user.username)
    return Token(access_token=access_token, refresh_token=refresh_token)

@app.post("/auth/refresh", response_model=Token)
async def refresh_token(body: RefreshRequest) -> Token:
    """Get new access token using refresh token."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid refresh token",
    )
    try:
        payload = jwt.decode(body.refresh_token, SECRET_KEY, algorithms=[ALGORITHM])
        username: Optional[str] = payload.get("sub")
        token_type: Optional[str] = payload.get("type")
        if username is None or token_type!= "refresh":
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = get_user(username)
    if user is None or user.disabled:
        raise credentials_exception

    new_access = create_access_token(user.username)
    new_refresh = create_refresh_token(user.username) # Rotate refresh token
    return Token(access_token=new_access, refresh_token=new_refresh)

@app.get("/users/me", response_model=UserPublic)
async def read_users_me(
    current_user: Annotated[UserInDB, Depends(get_current_active_user)]
) -> UserPublic:
    """Protected route. Needs valid Bearer token."""
    return UserPublic(**current_user.model_dump())

@app.get("/protected")
async def protected_route(
    current_user: Annotated[UserInDB, Depends(get_current_active_user)]
) -> Dict[str, str]:
    """Example protected endpoint"""
    return {"message": f"Hello {current_user.username}, this is protected data"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("154_jwt_auth_api:app", host="0.0.0.0", port=8000, reload=True)