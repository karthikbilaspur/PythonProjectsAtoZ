#!/usr/bin/env python3
"""Run shell command with asyncio.create_subprocess_shell."""
from __future__ import annotations

import argparse
import asyncio
import sys

async def run_cmd(cmd: str, timeout: float) -> None:
    try:
        proc = await asyncio.create_subprocess_shell(
            cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        print(stdout.decode())
        if proc.returncode!= 0:
            print(f"Stderr: {stderr.decode()}", file=sys.stderr)
            sys.exit(proc.returncode)
    except asyncio.TimeoutError:
        proc.kill()
        await proc.wait()
        print("Error: timeout", file=sys.stderr)
        sys.exit(1)

def main() -> None:
    parser = argparse.ArgumentParser(description="Async shell command")
    parser.add_argument("cmd", help="Shell command to run")
    parser.add_argument("--timeout", type=float, default=10.0, help="Timeout sec")
    args = parser.parse_args()
    asyncio.run(run_cmd(args.cmd, args.timeout))

if __name__ == "__main__":
    main()