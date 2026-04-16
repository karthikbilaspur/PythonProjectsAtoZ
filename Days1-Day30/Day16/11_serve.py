#!/usr/bin/env python3
"""Serve current dir on given port"""
import sys
import http.server, socketserver

def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    handler = http.server.SimpleHTTPRequestHandler
    with socketserver.TCPServer(("", port), handler) as httpd:
        print(f"Serving at http://localhost:{port}")
        print("Ctrl+C to stop")
        httpd.serve_forever()

if __name__ == "__main__":
    main()