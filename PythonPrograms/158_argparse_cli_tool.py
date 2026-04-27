#!/usr/bin/env python3
"""
158_argparse_cli_tool.py
Professional CLI with subcommands, help, validation
Usage:
  python 158_argparse_cli_tool.py deploy --env prod --replicas 3
  python 158_argparse_cli_tool.py logs --service api --follow
  python 158_argparse_cli_tool.py config show
"""
import argparse
import json
import sys
import os
from pathlib import Path
from typing import Optional

APP_NAME = "cloudctl"
CONFIG_PATH = Path.home() / f".{APP_NAME}" / "config.json"

# ==================== CONFIG HANDLING ====================
def load_config() -> dict:
    """Load ~/.cloudctl/config.json if exists"""
    if CONFIG_PATH.exists():
        try:
            return json.loads(CONFIG_PATH.read_text())
        except json.JSONDecodeError:
            print(f"Warning: invalid config at {CONFIG_PATH}", file=sys.stderr)
    return {}

def save_config(data: dict):
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(data, indent=2))
    print(f"Saved config to {CONFIG_PATH}")

# ==================== SUBCOMMAND HANDLERS ====================
def cmd_deploy(args):
    """Handler for 'deploy' subcommand"""
    config = load_config()
    env = args.env or config.get("default_env", "dev")

    if args.replicas < 1:
        raise ValueError("replicas must be >= 1")

    print(f"Deploying {args.service} to {env}...")
    print(f" Replicas: {args.replicas}")
    print(f" Image: {args.image or 'latest'}")
    if args.dry_run:
        print(" DRY RUN: no changes made")
    else:
        print(" ✓ Deployment triggered")
    if args.verbose:
        print(f" Config: {config}")

def cmd_logs(args):
    """Handler for 'logs' subcommand"""
    config = load_config()
    env = args.env or config.get("default_env", "dev")

    print(f"Fetching logs for {args.service} in {env}")
    if args.follow:
        print(" Following logs... press Ctrl+C to stop")
        try:
            # Simulate log stream
            import time
            for i in range(3):
                print(f" [{time.strftime('%H:%M:%S')}] {args.service}: log line {i}")
                time.sleep(0.5)
        except KeyboardInterrupt:
            print("\n Stopped")
    else:
        print(f" Showing last {args.lines} lines")
        for i in range(args.lines):
            print(f" log line {i}")

def cmd_config(args):
    """Handler for 'config' subcommand"""
    if args.config_cmd == "show":
        config = load_config()
        if not config:
            print("No config found")
        else:
            print(json.dumps(config, indent=2))
    elif args.config_cmd == "set":
        if not args.key or not args.value:
            raise ValueError("config set requires --key and --value")
        config = load_config()
        config[args.key] = args.value
        save_config(config)
    elif args.config_cmd == "path":
        print(CONFIG_PATH)

# ==================== ARGPARSE SETUP ====================
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=APP_NAME,
        description="CloudCtl - deploy and manage services",
        epilog="Run 'cloudctl <command> --help' for command-specific help",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose output"
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"{APP_NAME} 1.0.0"
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
        metavar="COMMAND",
        help="Available commands"
    )

    # ---------- deploy ----------
    p_deploy = subparsers.add_parser(
        "deploy",
        help="Deploy a service",
        description="Deploy a service to specified environment",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p_deploy.add_argument("service", help="Service name to deploy")
    p_deploy.add_argument(
        "-e", "--env",
        choices=["dev", "staging", "prod"],
        help="Target environment. Defaults to config default_env or 'dev'"
    )
    p_deploy.add_argument(
        "-r", "--replicas",
        type=int,
        default=1,
        metavar="N",
        help="Number of replicas"
    )
    p_deploy.add_argument(
        "--image",
        help="Docker image tag. Default: latest"
    )
    p_deploy.add_argument(
        "--dry-run",
        action="store_true",
        help="Print actions without executing"
    )
    p_deploy.set_defaults(func=cmd_deploy)

    # ---------- logs ----------
    p_logs = subparsers.add_parser(
        "logs",
        help="View service logs",
        description="Stream or tail logs from a service",
    )
    p_logs.add_argument("service", help="Service name")
    p_logs.add_argument(
        "-e", "--env",
        choices=["dev", "staging", "prod"],
        help="Environment to query"
    )
    group = p_logs.add_mutually_exclusive_group()
    group.add_argument(
        "-f", "--follow",
        action="store_true",
        help="Follow log output"
    )
    group.add_argument(
        "-n", "--lines",
        type=int,
        default=50,
        metavar="N",
        help="Number of lines to show"
    )
    p_logs.set_defaults(func=cmd_logs)

    # ---------- config ----------
    p_config = subparsers.add_parser(
        "config",
        help="Manage CLI configuration",
        description="View or edit ~/.cloudctl/config.json"
    )
    p_config.add_argument(
        "config_cmd",
        choices=["show", "set", "path"],
        help="Config action"
    )
    p_config.add_argument("--key", help="Config key for 'set'")
    p_config.add_argument("--value", help="Config value for 'set'")
    p_config.set_defaults(func=cmd_config)

    return parser

# ==================== MAIN ====================
def main(argv: Optional[list] = None):
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        # Every subparser sets func=handler
        args.func(args)
    except ValueError as e:
        parser.error(str(e)) # Prints error + usage, exits 2
    except KeyboardInterrupt:
        print("\nAborted", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        if args.verbose:
            raise
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()