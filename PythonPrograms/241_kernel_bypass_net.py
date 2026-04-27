#!/usr/bin/env python3
# kernel_bypass_net.py - AF_XDP kernel bypass example
# Requires: Linux 4.18+, root, libbpf, bcc

import socket
import os
import sys
import time
import ctypes
from bcc import BPF

# XDP program that redirects packets to AF_XDP socket
BPF_PROGRAM = """
#include <linux/bpf.h>
#include <linux/if_ether.h>

BPF_XSKMAP(xsks_map, 1);

int xdp_redirect(struct xdp_md *ctx) {
    int index = ctx->rx_queue_index;

    // Redirect all packets to userspace AF_XDP socket
    return bpf_redirect_map(&xsks_map, index, XDP_PASS);
}
"""

class AF_XDP:
    def __init__(self, iface, queue_id=0):
        self.iface = iface
        self.queue_id = queue_id
        self.sock = None
        self.bpf = None

    def setup_xdp(self):
        """Load XDP program and attach to interface"""
        self.bpf = BPF(text=BPF_PROGRAM)
        fn = self.bpf.load_func("xdp_redirect", BPF.XDP)
        self.bpf.attach_xdp(self.iface, fn, 0)
        print(f"XDP program attached to {self.iface}")

    def create_socket(self):
        """Create AF_XDP socket - requires Linux 5.3+ for easier API"""
        self.sock = socket.socket(socket.AF_XDP, socket.SOCK_RAW, 0)

        # Bind to specific interface + queue
        # Note: Full AF_XDP needs UMEM setup. This is simplified.
        try:
            self.sock.bind((self.iface, self.queue_id))
            print(f"AF_XDP socket bound to {self.iface} queue {self.queue_id}")
        except Exception as e:
            print(f"Failed to bind: {e}")
            print("Note: Full AF_XDP needs UMEM rings. Use libxdp C library or python-xdp")

    def recv_packets(self):
        """Receive packets - zero copy if UMEM set up correctly"""
        if not self.sock:
            raise RuntimeError("Socket not initialized")

        print("Listening for packets... Ctrl+C to stop")
        try:
            while True:
                data = self.sock.recv(2048)
                eth_header = data[:14]
                print(f"Packet: {len(data)} bytes | Dst MAC: {eth_header[:6].hex()}")
        except KeyboardInterrupt:
            pass

    def cleanup(self):
        if self.bpf:
            self.bpf.remove_xdp(self.iface, 0)
        if self.sock:
            self.sock.close()
        print("Cleanup done")

def main():
    if len(sys.argv)!= 2:
        print("Usage: sudo python3 kernel_bypass_net.py <interface>")
        print("Example: sudo python3 kernel_bypass_net.py eth0")
        sys.exit(1)

    if os.geteuid()!= 0:
        print("Must run as root for XDP")
        sys.exit(1)

    iface = sys.argv[1]
    xdp = AF_XDP(iface)

    try:
        xdp.setup_xdp()
        xdp.create_socket()
        xdp.recv_packets()
    finally:
        xdp.cleanup()

if __name__ == "__main__":
    main()