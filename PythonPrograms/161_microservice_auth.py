"""
161_microservice_auth.py
gRPC microservice for auth: register, login, verify, refresh
Run server: python 161_microservice_auth.py server
Run client: python 161_microservice_auth.py client

Requires: auth.proto compiled to auth_pb2.py and auth_pb2_grpc.py
"""
import sys
import time
import asyncio
from concurrent import futures
from typing import Dict, Optional
import bcrypt
import jwt
import grpc
from grpc import aio

# Generated from auth.proto
import auth_pb2
import auth_pb2_grpc

# ==================== CONFIG ====================
JWT_SECRET = "change-me-in-prod-use-env-var"
JWT_ALG = "HS256"
ACCESS_EXP = 900 # 15 min
REFRESH_EXP = 604800 # 7 days

# ==================== FAKE DB ====================
class UserDB:
    def __init__(self):
        self._users: Dict[str, dict] = {}
        self._next_id = 1

    def create(self, username: str, email: str, password: str) -> dict:
        if username in self._users:
            raise ValueError("Username exists")
        hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
        user = {"id": self._next_id, "username": username, "email": email, "password": hashed}
        self._users[username] = user
        self._next_id += 1
        return user

    def auth(self, username: str, password: str) -> Optional[dict]:
        user = self._users.get(username)
        if not user:
            return None
        if bcrypt.checkpw(password.encode(), user["password"]):
            return user
        return None

    def get_by_id(self, uid: int) -> Optional[dict]:
        for u in self._users.values():
            if u["id"] == uid:
                return u
        return None

db = UserDB()

# ==================== JWT UTILS ====================
def create_token(user_id: int, token_type: str) -> str:
    exp = int(time.time()) + (ACCESS_EXP if token_type == "access" else REFRESH_EXP)
    payload = {"sub": user_id, "type": token_type, "exp": exp}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALG)

def decode_token(token: str, expected_type: str) -> dict:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALG])
        if payload["type"]!= expected_type:
            raise ValueError("Wrong token type")
        return payload
    except jwt.ExpiredSignatureError:
        raise ValueError("Token expired")
    except jwt.InvalidTokenError:
        raise ValueError("Invalid token")

# ==================== INTERCEPTOR ====================
class LoggingInterceptor(aio.ServerInterceptor):
    async def intercept_service(self, continuation, handler_call_details):
        method = handler_call_details.method
        print(f"[gRPC] Called {method}")
        start = time.perf_counter()
        try:
            resp = await continuation(handler_call_details)
            elapsed = (time.perf_counter() - start) * 1000
            print(f"[gRPC] {method} OK {elapsed:.1f}ms")
            return resp
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            print(f"[gRPC] {method} ERR {elapsed:.1f}ms: {e}")
            raise

# ==================== gRPC SERVICE ====================
class AuthService(auth_pb2_grpc.AuthServiceServicer):
    async def Register(self, request, context):
        try:
            user = db.create(request.username, request.email, request.password)
            return auth_pb2.User(id=user["id"], username=user["username"], email=user["email"])
        except ValueError as e:
            await context.abort(grpc.StatusCode.ALREADY_EXISTS, str(e))

    async def Login(self, request, context):
        user = db.auth(request.username, request.password)
        if not user:
            await context.abort(grpc.StatusCode.UNAUTHENTICATED, "Invalid credentials")
        access = create_token(user["id"], "access")
        refresh = create_token(user["id"], "refresh")
        return auth_pb2.TokenPair(access_token=access, refresh_token=refresh)

    async def VerifyToken(self, request, context):
        try:
            payload = decode_token(request.access_token, "access")
            user = db.get_by_id(payload["sub"])
            if not user:
                await context.abort(grpc.StatusCode.NOT_FOUND, "User not found")
            return auth_pb2.VerifyResponse(valid=True, user_id=user["id"], username=user["username"])
        except ValueError as e:
            # Don't abort - return valid=false for expired tokens
            return auth_pb2.VerifyResponse(valid=False, user_id=0, username="")

    async def RefreshToken(self, request, context):
        try:
            payload = decode_token(request.refresh_token, "refresh")
            user = db.get_by_id(payload["sub"])
            if not user:
                await context.abort(grpc.StatusCode.NOT_FOUND, "User not found")
            access = create_token(user["id"], "access")
            refresh = create_token(user["id"], "refresh") # rotate
            return auth_pb2.TokenPair(access_token=access, refresh_token=refresh)
        except ValueError as e:
            await context.abort(grpc.StatusCode.UNAUTHENTICATED, str(e))

# ==================== SERVER ====================
async def serve():
    server = aio.server(
        futures.ThreadPoolExecutor(max_workers=10),
        interceptors=[LoggingInterceptor()]
    )
    auth_pb2_grpc.add_AuthServiceServicer_to_server(AuthService(), server)
    listen_addr = "[::]:50051"
    server.add_insecure_port(listen_addr)
    await server.start()
    print(f"gRPC AuthService listening on {listen_addr}")
    try:
        await server.wait_for_termination()
    except KeyboardInterrupt:
        await server.stop(5)

# ==================== CLIENT ====================
async def run_client():
    async with aio.insecure_channel("localhost:50051") as channel:
        stub = auth_pb2_grpc.AuthServiceStub(channel)

        print("=== Register ===")
        try:
            user = await stub.Register(auth_pb2.RegisterRequest(
                username="alice", email="alice@test.com", password="secret123"
            ))
            print(f"Registered: {user.id} {user.username}")
        except grpc.aio.AioRpcError as e:
            print(f"Register error: {e.code()} {e.details()}")

        print("\n=== Login ===")
        tokens = await stub.Login(auth_pb2.LoginRequest(username="alice", password="secret123"))
        print(f"Access: {tokens.access_token[:20]}...")
        print(f"Refresh: {tokens.refresh_token[:20]}...")

        print("\n=== Verify ===")
        verify = await stub.VerifyToken(auth_pb2.VerifyRequest(access_token=tokens.access_token))
        print(f"Valid: {verify.valid}, User: {verify.username} id={verify.user_id}")

        print("\n=== Refresh ===")
        new_tokens = await stub.RefreshToken(auth_pb2.RefreshRequest(refresh_token=tokens.refresh_token))
        print(f"New access: {new_tokens.access_token[:20]}...")

        print("\n=== Verify bad token ===")
        bad = await stub.VerifyToken(auth_pb2.VerifyRequest(access_token="bad"))
        print(f"Valid: {bad.valid}")

# ==================== MAIN ====================
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python 161_microservice_auth.py [server|client]")
        sys.exit(1)

    if sys.argv[1] == "server":
        asyncio.run(serve())
    elif sys.argv[1] == "client":
        asyncio.run(run_client())
    else:
        print("Unknown command")