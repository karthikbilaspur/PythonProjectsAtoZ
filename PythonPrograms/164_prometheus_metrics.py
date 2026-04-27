"""
164_prometheus_metrics.py
Expose /metrics endpoint for Prometheus monitoring
Run: uvicorn 164_prometheus_metrics:app --reload
Metrics: http://localhost:8000/metrics

pip install fastapi "uvicorn[standard]" prometheus-client
"""
import time
import random
from typing import Callable
from fastapi import FastAPI, Request, Response
from fastapi.responses import PlainTextResponse
from prometheus_client import Counter, Gauge, Histogram, Info, generate_latest, CONTENT_TYPE_LATEST
from prometheus_client import CollectorRegistry, REGISTRY
from starlette.middleware.base import BaseHTTPMiddleware

app = FastAPI(title="Prometheus Metrics Demo")

# ==================== METRIC DEFINITIONS ====================
# Counter: monotonically increasing. Use for requests, errors, tasks completed
REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"] # labels = dimensions
)

REQUEST_EXCEPTIONS = Counter(
    "http_request_exceptions_total",
    "Total exceptions raised by endpoint",
    ["endpoint"]
)

# Histogram: track distributions. Use for latency, size
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10) # SRE buckets
)

# Gauge: goes up and down. Use for queue size, memory, active connections
IN_PROGRESS = Gauge(
    "http_requests_inprogress",
    "In-progress HTTP requests",
    ["endpoint"]
)

ACTIVE_USERS = Gauge(
    "app_active_users",
    "Number of active users in last 5min"
)

# Info: key-value labels for version, build info
APP_INFO = Info("app_info", "Application info")
APP_INFO.info({"version": "1.2.3", "python": "3.11"})

# Business metric example
ORDERS_CREATED = Counter(
    "orders_created_total",
    "Total orders created",
    ["status"] # success, failed, refunded
)

ORDER_VALUE = Histogram(
    "order_value_dollars",
    "Distribution of order values",
    buckets=(1, 5, 10, 25, 50, 100, 250, 500, 1000, 5000)
)

# ==================== MIDDLEWARE: AUTO INSTRUMENT ====================
class PrometheusMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip /metrics itself to avoid recursion
        if request.url.path == "/metrics":
            return await call_next(request)

        method = request.method
        endpoint = request.url.path

        # Normalize high-cardinality paths: /user/123 -> /user/{id}
        # In prod: use request.scope["route"].path from FastAPI
        if endpoint.startswith("/user/"):
            endpoint = "/user/{id}"

        IN_PROGRESS.labels(endpoint=endpoint).inc()
        start = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        except Exception:
            REQUEST_EXCEPTIONS.labels(endpoint=endpoint).inc()
            raise
        finally:
            elapsed = time.perf_counter() - start
            REQUEST_LATENCY.labels(method=method, endpoint=endpoint).observe(elapsed)
            REQUEST_COUNT.labels(method=method, endpoint=endpoint, status=status_code).inc()
            IN_PROGRESS.labels(endpoint=endpoint).dec()

app.add_middleware(PrometheusMiddleware)

# ==================== METRICS ENDPOINT ====================
@app.get("/metrics", include_in_schema=False)
async def metrics():
    """
    Prometheus scrapes this. Returns text in OpenMetrics format.
    Must set correct Content-Type or Prometheus rejects it.
    """
    return PlainTextResponse(generate_latest(REGISTRY), media_type=CONTENT_TYPE_LATEST)

# ==================== DEMO ROUTES ====================
@app.get("/")
async def root():
    # Simulate work
    await asyncio_sleep()
    return {"msg": "ok"}

@app.get("/user/{user_id}")
async def get_user(user_id: int):
    await asyncio_sleep()
    if user_id == 404:
        raise ValueError("User not found") # triggers exception counter
    return {"user_id": user_id}

@app.post("/order")
async def create_order():
    await asyncio_sleep()
    status = random.choice(["success", "success", "success", "failed"]) # 75% success
    value = round(random.uniform(5, 500), 2)

    ORDERS_CREATED.labels(status=status).inc()
    if status == "success":
        ORDER_VALUE.observe(value)

    # Simulate updating gauge
    ACTIVE_USERS.set(random.randint(50, 200))
    return {"status": status, "value": value}

async def asyncio_sleep():
    """Simulate latency 5-200ms"""
    import asyncio
    await asyncio.sleep(random.uniform(0.005, 0.2))

# ==================== CUSTOM REGISTRY EXAMPLE ====================
# If you want to avoid default python/gc metrics, use custom registry:
# custom_registry = CollectorRegistry()
# REQUEST_COUNT = Counter("http_requests_total", "...", registry=custom_registry)
# return PlainTextResponse(generate_latest(custom_registry), media_type=CONTENT_TYPE_LATEST)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("164_prometheus_metrics:app", host="0.0.0.0", port=8000, reload=True)