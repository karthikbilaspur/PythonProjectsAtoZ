#!/usr/bin/env python3
"""Async TCP client for echo server."""
from __future__ import annotations

import argparse
import asyncio
import sys

async def tcp_echo(host: str, port: int, message: str) -> None:
    try:
        reader, writer = await asyncio.open_connection(host, port)
        writer.write(f"{message}\n".encode())
        await writer.drain()
        data = await reader.readline()
        print(f"Received: {data.decode().strip()}")
        writer.close()
        await writer.wait_closed()
    except ConnectionRefusedError:
        print(f"Error: cannot connect to {host}:{port}", file=sys.stderr)
        sys.exit(1)

def main() -> None:
    parser = argparse.ArgumentParser(description="TCP echo client")
    parser.add_argument("--host", default="127.0.0.1", help="Server host")
    parser.add_argument("--port", type=int, default=8888, help="Server port")
    parser.add_argument("message", nargs="?", default="hello", help="Message to send")
    args = parser.parse_args()
    asyncio.run(tcp_echo(args.host, args.port, args.message))

if __name__ == "__main__":
    main()