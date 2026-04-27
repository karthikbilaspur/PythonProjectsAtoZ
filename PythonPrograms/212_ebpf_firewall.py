#!/usr/bin/env python3
from bcc import BPF
import socket
import struct
import ctypes
import argparse
import signal
import sys
from pyroute2 import IPRoute

# eBPF C program: runs in kernel at XDP hook
# XDP = eXpress Data Path, processes packets right at NIC driver
bpf_program = """
#include <uapi/linux/bpf.h>
#include <linux/if_ether.h>
#include <linux/ip.h>
#include <linux/in.h>
#include <linux/tcp.h>
#include <linux/udp.h>

// Map to store blocked IPv4 addresses. Key = u32 IP, Value = u8 flag
BPF_HASH(blocked_ipv4, u32, u8);

// Map to store blocked destination ports. Key = u16 port, Value = u8 flag
BPF_HASH(blocked_ports, u16, u8);

// Stats map: 0 = total, 1 = passed, 2 = dropped
BPF_ARRAY(stats, u64, 3);

static __always_inline void update_stats(u32 idx) {
    u64 *val = stats.lookup(&idx);
    if (val) {
        __sync_fetch_and_add(val, 1);
    }
}

int xdp_firewall(struct xdp_md *ctx) {
    void *data_end = (void *)(long)ctx->data_end;
    void *data = (void *)(long)ctx->data;

    u32 stat_total = 0;
    u32 stat_pass = 1;
    u32 stat_drop = 2;
    update_stats(stat_total);

    // Parse Ethernet header
    struct ethhdr *eth = data;
    if ((void *)(eth + 1) > data_end)
        return XDP_PASS;

    // Only handle IPv4 for this example
    if (eth->h_proto!= bpf_htons(ETH_P_IP))
        goto pass;

    // Parse IP header
    struct iphdr *ip = (void *)(eth + 1);
    if ((void *)(ip + 1) > data_end)
        return XDP_PASS;

    u32 src_ip = ip->saddr; // already network byte order
    u8 *blocked = blocked_ipv4.lookup(&src_ip);
    if (blocked) {
        update_stats(stat_drop);
        return XDP_DROP; // Drop packet in kernel, CPU never sees it
    }

    // Check destination port for TCP/UDP
    if (ip->protocol == IPPROTO_TCP || ip->protocol == IPPROTO_UDP) {
        u16 dport = 0;
        if (ip->protocol == IPPROTO_TCP) {
            struct tcphdr *tcp = (void *)ip + (ip->ihl * 4);
            if ((void *)(tcp + 1) > data_end)
                goto pass;
            dport = tcp->dest; // network byte order
        } else {
            struct udphdr *udp = (void *)ip + (ip->ihl * 4);
            if ((void *)(udp + 1) > data_end)
                goto pass;
            dport = udp->dest;
        }

        u8 *port_blocked = blocked_ports.lookup(&dport);
        if (port_blocked) {
            update_stats(stat_drop);
            return XDP_DROP;
        }
    }

pass:
    update_stats(stat_pass);
    return XDP_PASS; // Let packet continue to network stack
}
"""

def ip_to_u32(ip_str):
    """Convert '1.2.3.4' to u32 in network byte order"""
    return struct.unpack("!I", socket.inet_aton(ip_str))[0]

def u32_to_ip(ip_int):
    """Convert u32 network byte order to '1.2.3.4'"""
    return socket.inet_ntoa(struct.pack("!I", ip_int))

def get_ifindex(iface):
    """Get interface index from name"""
    with IPRoute() as ipr:
        idx = ipr.link_lookup(ifname=iface)
        if not idx:
            raise ValueError(f"Interface {iface} not found")
        return idx[0]

def print_stats(bpf):
    stats = bpf["stats"]
    total = stats[ctypes.c_uint32(0)].value
    passed = stats[ctypes.c_uint32(1)].value
    dropped = stats[ctypes.c_uint32(2)].value
    print(f"\rPackets: total={total} passed={passed} dropped={dropped}", end="")

def main():
    parser = argparse.ArgumentParser(description="XDP Firewall - drop packets in kernel")
    parser.add_argument("-i", "--interface", required=True, help="Network interface, e.g. eth0")
    parser.add_argument("--block-ip", action="append", default=[], help="Block source IPv4, repeatable")
    parser.add_argument("--block-port", action="append", type=int, default=[], help="Block dest port, repeatable")
    parser.add_argument("--mode", choices=["generic", "native", "offload"], default="generic",
                        help="XDP mode: generic=SKB, native=driver, offload=NIC")
    args = parser.parse_args()

    # Load BPF program
    b = BPF(text=bpf_program)
    fn = b.load_func("xdp_firewall", BPF.XDP)

    # Attach to interface
    ifindex = get_ifindex(args.interface)
    flags = 0
    if args.mode == "native":
        flags |= BPF.XDP_FLAGS_DRV_MODE
    elif args.mode == "offload":
        flags |= BPF.XDP_FLAGS_HW_MODE
    else:
        flags |= BPF.XDP_FLAGS_SKB_MODE

    b.attach_xdp(args.interface, fn, flags)
    print(f"XDP firewall attached to {args.interface} in {args.mode} mode")

    # Populate blocklists from userspace
    blocked_ipv4 = b["blocked_ipv4"]
    blocked_ports = b["blocked_ports"]

    for ip in args.block_ip:
        ip_u32 = ip_to_u32(ip)
        blocked_ipv4[ctypes.c_uint32(ip_u32)] = ctypes.c_uint8(1)
        print(f"Blocking IP: {ip}")

    for port in args.block_port:
        # Ports in eBPF maps are network byte order
        port_net = socket.htons(port)
        blocked_ports[ctypes.c_uint16(port_net)] = ctypes.c_uint8(1)
        print(f"Blocking port: {port}")

    print("Press Ctrl+C to detach and exit...")

    def signal_handler(sig, frame):
        print("\nDetaching XDP program...")
        b.remove_xdp(args.interface, flags)
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Live stats loop
    try:
        while True:
            print_stats(b)
            signal.pause()
    except KeyboardInterrupt:
        signal_handler(None, None)

if __name__ == "__main__":
    if sys.version_info < (3, 6):
        print("Python 3.6+ required")
        sys.exit(1)
    main()