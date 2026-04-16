#!/usr/bin/env python3
"""Async TCP echo server. Ctrl+C to stop."""
from __future__ import annotations

import argparse
import asyncio

async def handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    addr = writer.get_extra_info("peername")
    print(f"Connect {addr}")
    try:
        while data := await reader.readline():
            msg = data.decode().strip()
            print(f"Recv: {msg}")
            writer.write(f"Echo: {msg}\n".encode())
            await writer.drain()
    except asyncio.CancelledError:
        pass
    finally:
        writer.close()
        await writer.wait_closed()
        print(f"Close {addr}")

async def main_async(host: str, port: int) -> None:
    server = await asyncio.start_server(handle, host, port)
    addr = ", ".join(str(s.getsockname()) for s in server.sockets)
    print(f"Serving on {addr}")
    async with server:
        await server.serve_forever()

def main() -> None:
    parser = argparse.ArgumentParser(description="Async echo server")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host")
    parser.add_argument("--port", type=int, default=8888, help="Bind port")
    args = parser.parse_args()
    try:
        asyncio.run(main_async(args.host, args.port))
    except KeyboardInterrupt:
        print("\nShutdown")

if __name__ == "__main__":
    main()