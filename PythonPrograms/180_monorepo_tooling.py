import os
import json
import subprocess
from typing import Dict, List, Set


class Package:
    def __init__(self, name: str, path: str, deps: List[str]):
        self.name = name
        self.path = path
        self.deps = deps


class MonorepoManager:
    """
    Simple Python monorepo tool:
    - Load packages from config
    - Resolve dependency order
    - Run commands per package
    """

    def __init__(self, config_path: str = "monorepo.json"):
        self.config_path = config_path
        self.packages: Dict[str, Package] = {}
        self._load_config()

    # ----------------------------
    # Load Config
    # ----------------------------
    def _load_config(self):
        with open(self.config_path) as f:
            data = json.load(f)

        for pkg in data["packages"]:
            self.packages[pkg["name"]] = Package(
                name=pkg["name"],
                path=pkg["path"],
                deps=pkg.get("dependencies", [])
            )

    # ----------------------------
    # Topological Sort (DAG)
    # ----------------------------
    def _topo_sort(self) -> List[str]:
        visited = set()
        temp = set()
        result = []

        def visit(pkg_name: str):
            if pkg_name in temp:
                raise RuntimeError(f"Circular dependency detected: {pkg_name}")
            if pkg_name not in visited:
                temp.add(pkg_name)
                for dep in self.packages[pkg_name].deps:
                    visit(dep)
                temp.remove(pkg_name)
                visited.add(pkg_name)
                result.append(pkg_name)

        for pkg in self.packages:
            visit(pkg)

        return result

    # ----------------------------
    # Run Command
    # ----------------------------
    def run(self, command: str, target: str = "all"):
        order = self._topo_sort()

        if target != "all":
            order = [p for p in order if p == target]

        for pkg_name in order:
            pkg = self.packages[pkg_name]
            print(f"\n[RUN] {pkg.name} -> {command}")

            result = subprocess.run(
                command,
                shell=True,
                cwd=pkg.path
            )

            if result.returncode != 0:
                raise RuntimeError(f"Command failed in {pkg.name}")

    # ----------------------------
    # List Packages
    # ----------------------------
    def list(self):
        for name, pkg in self.packages.items():
            print(f"{name} -> {pkg.path} (deps: {pkg.deps})")

    # ----------------------------
    # Build All
    # ----------------------------
    def build(self):
        self.run("python -m build")

    # ----------------------------
    # Test All
    # ----------------------------
    def test(self):
        self.run("pytest")


# ----------------------------
# Example monorepo.json
# ----------------------------
"""
{
  "packages": [
    {
      "name": "core",
      "path": "packages/core",
      "dependencies": []
    },
    {
      "name": "api",
      "path": "packages/api",
      "dependencies": ["core"]
    },
    {
      "name": "worker",
      "path": "packages/worker",
      "dependencies": ["core"]
    }
  ]
}
"""

# ----------------------------
# CLI Usage
# ----------------------------
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("command", help="run/list/build/test")
    parser.add_argument("--target", default="all")

    args = parser.parse_args()

    manager = MonorepoManager()

    if args.command == "list":
        manager.list()
    elif args.command == "build":
        manager.build()
    elif args.command == "test":
        manager.test()
    elif args.command == "run":
        cmd = input("Enter shell command: ")
        manager.run(cmd, args.target)