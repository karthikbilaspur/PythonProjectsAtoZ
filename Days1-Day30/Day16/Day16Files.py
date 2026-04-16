#!/usr/bin/env python3
"""Day 16 Runner: demos all 15 networking tools"""
import subprocess, sys

files = [
    ("01_get.py", "https://httpbin.org/get"),
    ("02_headers.py", "https://httpbin.org/get"),
    ("03_status.py", "https://google.com"),
    ("04_json_api.py", "https://api.github.com"),
    ("07_url_parse.py", "https://example.com/path?q=1#frag"),
    ("08_url_build.py",),
    ("09_port_check.py", "google.com", "443"),
    ("10_ip_info.py", "192.168.1.1"),
    ("11_server.py"),
    ("12_timeout.py"),
    ("13_user_ageny.py"),
    ("14_head.py"),
    ("15_resolve.py", "github.com"),

]

def main():
    print("Day 16: Running all demos\n")
    for args in files:
        cmd = ["python"] + list(args)
        print(f"\n=== Running: {' '.join(args)} ===")
        subprocess.run(cmd)

if __name__ == "__main__":
    main()