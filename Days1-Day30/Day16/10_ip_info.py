#!/usr/bin/env python3
"""Check if IP is private/loopback/global"""
import sys, ipaddress

def main():
    if len(sys.argv) < 2:
        print("Usage: python 10_ip_info.py <ip>")
        sys.exit(1)
    ip = ipaddress.ip_address(sys.argv[1])
    print(f"IP: {ip}")
    print(f"Private: {ip.is_private}")
    print(f"Loopback: {ip.is_loopback}")
    print(f"Global: {ip.is_global}")

if __name__ == "__main__":
    main()