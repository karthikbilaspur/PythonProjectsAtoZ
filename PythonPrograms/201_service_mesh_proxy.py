"""
201_service_mesh_proxy.py - Envoy-style L7 HTTP proxy in Python + asyncio

Features: routing, retries, timeouts, metrics, x-request-id, basic load balance.
Not prod-grade, but shows service mesh data plane concepts.
Run: pip install aiohttp
     python 201_service_mesh_proxy.py --port 8000
     curl -H "Host: api.local" http://localhost:8000/users
"""
import asyncio
import argparse
import time
import uuid
from collections import defaultdict
from aiohttp import web, ClientSession, ClientTimeout, ClientError

# --- 1. Config: static routing table like Envoy route_config ---
ROUTES = {
    "api.local": [
        {"endpoint": "http://httpbin.org", "weight": 100},
    ],
    "web.local": [
        {"endpoint": "http://example.com", "weight": 70},
        {"endpoint": "http://example.org", "weight": 30},
    ],
}
RETRY_CODES = {502, 503, 504}
MAX_RETRIES = 2
UPSTREAM_TIMEOUT = 3.0 # seconds

# --- 2. Metrics: per-route counters ---
metrics = defaultdict(lambda: defaultdict(int))

def pick_backend(host: str):
    """Weighted random load balancing across backends."""
    backends = ROUTES.get(host, [])
    if not backends:
        return None
    weights = [b["weight"] for b in backends]
    total = sum(weights)
    r = random.uniform(0, total)
    upto = 0
    for b, w in zip(backends, weights):
        if upto + w >= r:
            return b["endpoint"]
        upto += w
    return backends[0]["endpoint"]

# --- 3. Core proxy handler: L7 HTTP ---
async def proxy_handler(request: web.Request, session: ClientSession):
    start = time.time()
    req_id = request.headers.get("x-request-id", str(uuid.uuid4()))
    host = request.headers.get("Host", "").split(":")[0]

    # Route matching
    backend = pick_backend(host)
    if not backend:
        metrics[host]["404"] += 1
        return web.Response(status=404, text=f"No route for Host: {host}")

    # Build upstream URL
    upstream_url = backend + str(request.rel_url)
    headers = dict(request.headers)
    headers["x-request-id"] = req_id
    headers["x-forwarded-for"] = request.remote or "unknown"
    headers.pop("Host", None) # let aiohttp set it

    body = await request.read()
    attempt = 0
    last_err = None

    # Retry loop: Envoy-style
    while attempt <= MAX_RETRIES:
        attempt += 1
        try:
            timeout = ClientTimeout(total=UPSTREAM_TIMEOUT)
            async with session.request(
                request.method, upstream_url, headers=headers,
                data=body, timeout=timeout, allow_redirects=False
            ) as resp:
                resp_body = await resp.read()
                # Success or non-retriable code
                if resp.status not in RETRY_CODES or attempt > MAX_RETRIES:
                    latency = int((time.time() - start) * 1000)
                    metrics[host][str(resp.status)] += 1
                    metrics[host]["latency_ms_sum"] += latency
                    metrics[host]["requests"] += 1
                    print(f"[{req_id}] {request.method} {host} -> {resp.status} "
                          f"{latency}ms attempt={attempt}")
                    # Propagate response
                    return web.Response(
                        status=resp.status,
                        body=resp_body,
                        headers={k: v for k, v in resp.headers.items()
                                 if k.lower() not in ("transfer-encoding", "connection")}
                    )
                last_err = f"HTTP {resp.status}"
        except (ClientError, asyncio.TimeoutError) as e:
            last_err = str(e)
            if attempt > MAX_RETRIES:
                break
        await asyncio.sleep(0.05 * attempt) # backoff

    # All retries failed
    metrics[host]["5xx"] += 1
    print(f"[{req_id}] {request.method} {host} -> 502 after {attempt} attempts: {last_err}")
    return web.Response(status=502, text=f"Bad Gateway: {last_err}")

# --- 4. Admin endpoints: metrics + config ---
async def metrics_handler(_):
    lines = ["# HELP proxy_requests_total\n# TYPE proxy_requests_total counter"]
    for host, vals in metrics.items():
        for k, v in vals.items():
            lines.append(f'proxy_requests_total{{host="{host}",key="{k}"}} {v}')
    return web.Response(text="\n".join(lines), content_type="text/plain")

async def ready_handler(_):
    return web.Response(text="OK")

# --- 5. Server setup ---
async def init_app():
    app = web.Application()
    app.router.add_route("*", "/metrics", metrics_handler)
    app.router.add_route("*", "/ready", ready_handler)
    app.router.add_route("*", "/{path:.*}", proxy_handler) # catch-all proxy
    # One shared ClientSession for connection pooling
    app["client_session"] = ClientSession()
    return app

async def cleanup(app):
    await app["client_session"].close()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    app = asyncio.run(init_app())
    app.on_cleanup.append(cleanup)
    print(f"Envoy-style proxy listening on :{args.port}")
    print(f"Routes: {list(ROUTES.keys())}")
    web.run_app(app, port=args.port)

if __name__ == "__main__":
    import random # for load balancing
    main()