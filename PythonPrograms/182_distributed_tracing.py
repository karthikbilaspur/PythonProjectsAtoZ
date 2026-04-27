"""
182_distributed_tracing.py - OpenTelemetry Distributed Tracing Demo

3 microservices: gateway -> orders -> inventory
Each service creates spans. Trace context propagates via HTTP headers.
Run: pip install fastapi uvicorn opentelemetry-sdk opentelemetry-exporter-otlp \
     opentelemetry-instrumentation-fastapi opentelemetry-instrumentation-requests

Terminal 1: python 182_distributed_tracing.py gateway
Terminal 2: python 182_distributed_tracing.py orders
Terminal 3: python 182_distributed_tracing.py inventory
Then: curl http://localhost:8000/checkout/42

View traces: Use Jaeger all-in-one: docker run -p 16686:16686 -p 4317:4317 jaegertracing/all-in-one
UI: http://localhost:16686
"""
import sys
import requests
import uvicorn
from fastapi import FastAPI, Request
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry.propagate import inject, extract
from opentelemetry.trace import Status, StatusCode

def setup_tracer(service_name: str):
    """Configure OTel tracer for a service. Exports to localhost:4317 OTLP/gRPC"""
    resource = Resource(attributes={"service.name": service_name})
    provider = TracerProvider(resource=resource)
    # OTLP exporter sends spans to Jaeger/Tempo/Collector
    processor = BatchSpanProcessor(OTLPSpanExporter(endpoint="http://localhost:4317", insecure=True))
    provider.add_span_processor(processor)
    trace.set_tracer_provider(provider)
    # Auto-instrument FastAPI + requests so context propagates
    RequestsInstrumentor().instrument()
    return trace.get_tracer(__name__)

# --- Service 1: Gateway ---
def create_gateway():
    app = FastAPI()
    tracer = setup_tracer("gateway")
    FastAPIInstrumentor.instrument_app(app)

    @app.get("/checkout/{item_id}")
    async def checkout(item_id: int, request: Request):
        # Root span is auto-created by FastAPIInstrumentor
        with tracer.start_as_current_span("gateway.validate_item") as span:
            span.set_attribute("item.id", item_id)
            if item_id <= 0:
                span.set_status(Status(StatusCode.ERROR, "Invalid item"))
                return {"error": "invalid item"}

        # Call downstream service. Context auto-injected into headers by RequestsInstrumentor
        with tracer.start_as_current_span("gateway.call_orders") as span:
            span.set_attribute("downstream.service", "orders")
            try:
                # requests is auto-instrumented: injects traceparent header
                resp = requests.get(f"http://localhost:8001/create_order/{item_id}", timeout=2)
                resp.raise_for_status()
                return {"status": "ok", "order": resp.json()}
            except Exception as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                return {"error": "orders failed"}
    return app

# --- Service 2: Orders ---
def create_orders():
    app = FastAPI()
    tracer = setup_tracer("orders")
    FastAPIInstrumentor.instrument_app(app)

    @app.get("/create_order/{item_id}")
    async def create_order(item_id: int, request: Request):
        # Extract parent context from headers. FastAPIInstrumentor does this, but showing manual way too
        # ctx = extract(request.headers)
        # with tracer.start_as_current_span("create_order", context=ctx):

        with tracer.start_as_current_span("orders.reserve_inventory") as span:
            span.set_attribute("item.id", item_id)
            # Call inventory service
            try:
                resp = requests.get(f"http://localhost:8002/check_stock/{item_id}", timeout=2)
                stock = resp.json().get("stock", 0)
                span.set_attribute("inventory.stock", stock)
                if stock < 1:
                    span.set_status(Status(StatusCode.ERROR, "Out of stock"))
                    return {"error": "out of stock"}
                return {"order_id": f"ord_{item_id}", "stock": stock}
            except Exception as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                return {"error": "inventory failed"}
    return app

# --- Service 3: Inventory ---
def create_inventory():
    app = FastAPI()
    tracer = setup_tracer("inventory")
    FastAPIInstrumentor.instrument_app(app)

    @app.get("/check_stock/{item_id}")
    async def check_stock(item_id: int):
        with tracer.start_as_current_span("db.query_stock") as span:
            span.set_attribute("db.system", "mock")
            span.set_attribute("item.id", item_id)
            # Simulate DB lookup
            stock = 10 if item_id % 2 == 0 else 0
            span.set_attribute("db.result", stock)
            return {"item_id": item_id, "stock": stock}
    return app

# --- Run one service based on CLI arg ---
if __name__ == "__main__":
    service = sys.argv[1] if len(sys.argv) > 1 else "gateway"
    port_map = {"gateway": 8000, "orders": 8001, "inventory": 8002}
    app_map = {"gateway": create_gateway, "orders": create_orders, "inventory": create_inventory}

    if service not in app_map:
        print("Usage: python 182_distributed_tracing.py [gateway|orders|inventory]")
        sys.exit(1)

    print(f"Starting {service} on port {port_map[service]}")
    uvicorn.run(app_map[service](), port=port_map[service])