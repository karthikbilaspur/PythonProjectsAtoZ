"""
165_locust_load_test.py
Load test API with 10k concurrent users using Locust
Run: locust -f 165_locust_load_test.py --host=http://localhost:8000
Web UI: http://localhost:8089

Headless run: locust -f 165_locust_load_test.py --host=http://localhost:8000 \
  --users 10000 --spawn-rate 500 --run-time 5m --headless --html report.html
"""
import random
import json
from locust import HttpUser, task, between, events
from locust.exception import RescheduleTask

# ==================== CUSTOM METRICS ====================
from locust.runners import MasterRunner
@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    print("Load test starting. Target: 10k users")

@events.request.add_listener
def on_request(request_type, name, response_time, response_length, exception, **kw):
    # Track slow requests >1s
    if response_time > 1000:
        print(f"SLOW: {name} took {response_time}ms")

# ==================== USER BEHAVIOR ====================
class WebsiteUser(HttpUser):
    # Wait 1-3s between tasks to simulate real user think time
    wait_time = between(1, 3)

    # Host is passed via --host flag. This is fallback.
    host = "http://localhost:8000"

    def on_start(self):
        """Called when user starts. Login once per user."""
        self.user_id = random.randint(1, 100000)
        # Example: login and store token
        # resp = self.client.post("/login", json={"user": f"user{self.user_id}"})
        # self.token = resp.json()["token"]
        # self.client.headers["Authorization"] = f"Bearer {self.token}"

    @task(10) # weight=10: run 10x more often than weight=1 tasks
    def view_homepage(self):
        """Most common: GET /"""
        with self.client.get("/", name="/", catch_response=True) as resp:
            if resp.status_code!= 200:
                resp.failure(f"Got {resp.status_code}")
            elif resp.elapsed.total_seconds() > 2:
                resp.failure("Homepage too slow")

    @task(5)
    def view_user_profile(self):
        """GET /user/{id}"""
        uid = random.randint(1, 10000)
        # name param groups all /user/123 calls under /user/{id} in stats
        self.client.get(f"/user/{uid}", name="/user/{id}")

    @task(3)
    def create_order(self):
        """POST /order - heavier endpoint"""
        payload = {"amount": round(random.uniform(5, 500), 2)}
        with self.client.post("/order", json=payload, name="/order", catch_response=True) as resp:
            if resp.status_code >= 400:
                resp.failure(f"Order failed: {resp.text}")
            else:
                try:
                    data = resp.json()
                    if data.get("status")!= "success":
                        resp.failure(f"Business failure: {data}")
                except Exception as e:
                    resp.failure(f"Bad JSON: {e}")

    @task(1)
    def trigger_404(self):
        """Occasional 404 to test error handling"""
        self.client.get("/notfound", name="/notfound")

    @task(1)
    def trigger_500(self):
        """Occasional 500 via /user/404 which we know raises"""
        self.client.get("/user/404", name="/user/{id} [500]")

# ==================== API LOAD USER ====================
class APIUser(HttpUser):
    """
    Separate user class to simulate API clients vs browser users.
    Different wait_time and task distribution.
    """
    wait_time = between(0.1, 0.5) # APIs hit harder
    weight = 2 # 2x fewer than WebsiteUser by default. Set via --class-picker in UI

    @task
    def health_check(self):
        self.client.get("/", name="Health")

    @task(3)
    def burst_orders(self):
        # API clients might batch
        for _ in range(5):
            self.client.post("/order", json={"amount": 10}, name="/order [batch]")

# ==================== DISTRIBUTED RUN ====================
"""
For 10k users, 1 machine may hit CPU/file descriptor limits.
Run distributed:

Terminal 1 - master:
locust -f 165_locust_load_test.py --master --host=http://target-api

Terminal 2,3,4 - workers:
locust -f 165_locust_load_test.py --worker --master-host=<master-ip>

Each worker spawns users. Total = sum of all workers.
Monitor with: ulimit -n 65536, and tune --spawn-rate to avoid SYN flood.
"""

if __name__ == "__main__":
    print("Run with: locust -f 165_locust_load_test.py --host=http://localhost:8000")