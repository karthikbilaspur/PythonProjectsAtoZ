import time
import requests
import subprocess
from typing import Literal

Environment = Literal["blue", "green"]


class BlueGreenDeployer:
    """
    Zero-downtime deployment using Blue-Green strategy.

    Flow:
    1. Detect active environment
    2. Deploy to inactive environment
    3. Health check
    4. Switch traffic
    5. Optional rollback if failure
    """

    def __init__(
        self,
        health_check_url_template: str,
        switch_command: str,
        deploy_command_template: str,
        health_timeout: int = 30,
        check_interval: float = 2.0,
    ):
        """
        Args:
            health_check_url_template: e.g. http://{env}.example.com/health
            switch_command: shell command to switch traffic
            deploy_command_template: e.g. "docker-compose -f docker-compose.{env}.yml up -d"
            health_timeout: max seconds to wait for health
            check_interval: delay between checks
        """
        self.health_url_template = health_check_url_template
        self.switch_command = switch_command
        self.deploy_cmd_template = deploy_command_template
        self.health_timeout = health_timeout
        self.check_interval = check_interval

    # ----------------------------
    # Detect Active Environment
    # ----------------------------
    def get_active_environment(self) -> Environment:
        """
        Replace this with real logic:
        - read from config
        - query load balancer
        - check DNS / nginx config
        """
        # Example stub (change this!)
        with open("active_env.txt", "r") as f:
            return f.read().strip()

    def get_inactive_environment(self, active: Environment) -> Environment:
        return "green" if active == "blue" else "blue"

    # ----------------------------
    # Deploy
    # ----------------------------
    def deploy(self, env: Environment):
        print(f"[INFO] Deploying to {env} environment...")

        cmd = self.deploy_cmd_template.format(env=env)
        result = subprocess.run(cmd, shell=True)

        if result.returncode != 0:
            raise RuntimeError(f"Deployment failed for {env}")

    # ----------------------------
    # Health Check
    # ----------------------------
    def wait_for_health(self, env: Environment):
        print(f"[INFO] Waiting for {env} to become healthy...")

        url = self.health_url_template.format(env=env)
        deadline = time.time() + self.health_timeout

        while time.time() < deadline:
            try:
                res = requests.get(url, timeout=3)
                if res.status_code == 200:
                    print(f"[SUCCESS] {env} is healthy")
                    return
            except requests.RequestException:
                pass

            time.sleep(self.check_interval)

        raise TimeoutError(f"{env} failed health check")

    # ----------------------------
    # Switch Traffic
    # ----------------------------
    def switch_traffic(self, env: Environment):
        print(f"[INFO] Switching traffic to {env}...")

        cmd = self.switch_command.format(env=env)
        result = subprocess.run(cmd, shell=True)

        if result.returncode != 0:
            raise RuntimeError("Traffic switch failed")

        # Update active env record
        with open("active_env.txt", "w") as f:
            f.write(env)

    # ----------------------------
    # Rollback
    # ----------------------------
    def rollback(self, previous_env: Environment):
        print(f"[ROLLBACK] Reverting to {previous_env}...")
        self.switch_traffic(previous_env)

    # ----------------------------
    # Full Deploy Flow
    # ----------------------------
    def run(self):
        active = self.get_active_environment()
        inactive = self.get_inactive_environment(active)

        print(f"[INFO] Active: {active}, Deploying to: {inactive}")

        try:
            self.deploy(inactive)
            self.wait_for_health(inactive)
            self.switch_traffic(inactive)

            print("[SUCCESS] Deployment completed with zero downtime 🚀")

        except Exception as e:
            print(f"[ERROR] {e}")
            self.rollback(active)
            print("[INFO] Rollback completed")


# ----------------------------
# Example Usage
# ----------------------------
if __name__ == "__main__":
    deployer = BlueGreenDeployer(
        health_check_url_template="http://{env}.example.com/health",
        switch_command="echo switching to {env}",  # replace with nginx reload / LB switch
        deploy_command_template="echo deploy {env}",  # replace with docker/k8s command
    )

    deployer.run()