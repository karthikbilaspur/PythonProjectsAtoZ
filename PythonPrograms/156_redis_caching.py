"""
156_redis_caching.py
Cache expensive API calls with Redis
Run: uvicorn 156_redis_caching:app --reload
Needs Redis running: docker run -d -p 6379:6379 redis:7-alpine

pip install fastapi "uvicorn[standard]" redis httpx
"""
import json
import hashlib
import time
import asyncio
from typing import Optional, Any
import httpx
import redis.asyncio as redis
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel

app = FastAPI(title="Redis Caching Demo")

# ==================== REDIS SETUP ====================
REDIS_URL = "redis://localhost:6379/0"
redis_client: Optional[redis.Redis] = None

async def get_redis() -> redis.Redis:
    """Dependency: get redis connection per request"""
    global redis_client
    if redis_client is None:
        redis_client = redis.from_url(REDIS_URL, decode_responses=True)
    return redis_client

@app.on_event("shutdown")
async def shutdown():
    if redis_client:
        await redis_client.close()

# ==================== CACHE UTILS ====================
def make_cache_key(prefix: str, **kwargs) -> str:
    """Create deterministic cache key from params"""
    # Sort kwargs so key is stable: user_id=1&city=tokyo == city=tokyo&user_id=1
    key_data = "&".join(f"{k}={v}" for k, v in sorted(kwargs.items()))
    key_hash = hashlib.md5(key_data.encode()).hexdigest()
    return f"{prefix}:{key_hash}"

async def get_or_set_cache(
    r: redis.Redis,
    key: str,
    fetch_func,
    ttl: int = 300 # 5 min default
) -> Any:
    """
    Cache-aside pattern:
    1. Check cache
    2. If miss, call fetch_func()
    3. Store in cache with TTL
    4. Return result
    """
    # 1. Try cache
    cached = await r.get(key)
    if cached:
        print(f"CACHE HIT: {key}")
        return json.loads(cached)

    # 2. Cache miss - fetch data
    print(f"CACHE MISS: {key}")
    start = time.perf_counter()
    data = await fetch_func()
    elapsed = time.perf_counter() - start
    print(f"Fetched in {elapsed:.2f}s")

    # 3. Store with TTL
    await r.setex(key, ttl, json.dumps(data))
    return data

# ==================== EXPENSIVE "API" ====================
async def expensive_weather_api(city: str) -> dict:
    """Simulate slow 3rd party API call"""
    await asyncio.sleep(2) # Fake 2s latency
    return {
        "city": city,
        "temp_c": 22,
        "condition": "sunny",
        "fetched_at": time.time(),
        "source": "slow-api"
    }

async def expensive_github_stars(repo: str) -> dict:
    """Real API call example with httpx"""
    async with httpx.AsyncClient() as client:
        # This actually hits GitHub. Without cache, you get rate limited fast
        url = f"https://api.github.com/repos/{repo}"
        resp = await client.get(url, timeout=10.0)
        resp.raise_for_status()
        data = resp.json()
        return {
            "repo": repo,
            "stars": data["stargazers_count"],
            "forks": data["forks_count"],
            "fetched_at": time.time()
        }

# ==================== ROUTES ====================
class WeatherResponse(BaseModel):
    city: str
    temp_c: int
    condition: str
    fetched_at: float
    source: str
    cache_status: str

@app.get("/weather/{city}", response_model=WeatherResponse)
async def get_weather(city: str, r: redis.Redis = Depends(get_redis)):
    """Cached weather endpoint. TTL = 60s for demo."""
    key = make_cache_key("weather", city=city.lower())

    async def fetch():
        return await expensive_weather_api(city)

    # Check if key exists to know if we hit cache
    exists = await r.exists(key)
    data = await get_or_set_cache(r, key, fetch, ttl=60)

    return {**data, "cache_status": "hit" if exists else "miss"}

@app.get("/github/{owner}/{repo}")
async def get_github_stats(owner: str, repo: str, r: redis.Redis = Depends(get_redis)):
    """Cached GitHub API. TTL = 5 min. Saves you from rate limits."""
    key = make_cache_key("github", repo=f"{owner}/{repo}")

    async def fetch():
        return await expensive_github_stars(f"{owner}/{repo}")

    exists = await r.exists(key)
    data = await get_or_set_cache(r, key, fetch, ttl=300)
    return {**data, "cache_status": "hit" if exists else "miss"}

@app.delete("/cache/weather/{city}")
async def invalidate_weather(city: str, r: redis.Redis = Depends(get_redis)):
    """Manual cache invalidation"""
    key = make_cache_key("weather", city=city.lower())
    deleted = await r.delete(key)
    if deleted:
        return {"status": "deleted", "key": key}
    raise HTTPException(404, "Key not found")

@app.get("/cache/stats")
async def cache_stats(r: redis.Redis = Depends(get_redis)):
    """Redis stats for debugging"""
    info = await r.info("stats")
    return {
        "keyspace_hits": info["keyspace_hits"],
        "keyspace_misses": info["keyspace_misses"],
        "hit_rate": round(
            info["keyspace_hits"] / max(1, info["keyspace_hits"] + info["keyspace_misses"]), 3
        ),
    }

# ==================== DECORATOR VERSION ====================
def redis_cache(prefix: str, ttl: int = 300):
    """Decorator version for cleaner code"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            r = await get_redis()
            key = make_cache_key(prefix, **kwargs)

            async def fetch():
                return await func(*args, **kwargs)

            return await get_or_set_cache(r, key, fetch, ttl)
        return wrapper
    return decorator

@app.get("/weather-deco/{city}")
@redis_cache(prefix="weather_deco", ttl=60)
async def get_weather_deco(city: str):
    """Same as /weather but using decorator"""
    return await expensive_weather_api(city)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("156_redis_caching:app", host="0.0.0.0", port=8000, reload=True)