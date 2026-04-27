#!/usr/bin/env python3
import sys
import os
import time
import argparse
import ctypes
from multiprocessing import Process, Value

# DPDK Python bindings from dpdk/python after install
try:
    import dpdk
    from dpdk import rte_eal, rte_ethdev, rte_mempool, rte_mbuf, rte_ring
    from dpdk.rte_ether import ether_addr, ether_hdr
    from dpdk.rte_ip import ipv4_hdr
    from dpdk.rte_udp import udp_hdr
except ImportError:
    print("DPDK Python bindings not found. Build DPDK with -Dpython=true")
    print("Then: export PYTHONPATH=/usr/local/lib/python3.x/site-packages")
    sys.exit(1)

# Packet template: Ethernet + IPv4 + UDP + payload
class PacketTemplate:
    def __init__(self, src_mac, dst_mac, src_ip, dst_ip, src_port, dst_port, pkt_size):
        self.pkt_size = pkt_size
        self.payload_len = pkt_size - 14 - 20 - 8 # eth + ip + udp

        if self.payload_len < 0:
            raise ValueError("pkt_size too small, min 42 bytes")

        # Build headers manually for speed
        self.eth = ether_hdr()
        self.eth.d_addr.addr_bytes[:] = bytes.fromhex(dst_mac.replace(':', ''))
        self.eth.s_addr.addr_bytes[:] = bytes.fromhex(src_mac.replace(':', ''))
        self.eth.ether_type = 0x0008 # IPv4, little endian

        self.ip = ipv4_hdr()
        self.ip.version_ihl = 0x45
        self.ip.type_of_service = 0
        self.ip.total_length = 20 + 8 + self.payload_len
        self.ip.total_length = ((self.ip.total_length & 0xFF) << 8) | (self.ip.total_length >> 8) # to network byte order
        self.ip.packet_id = 0
        self.ip.fragment_offset = 0
        self.ip.time_to_live = 64
        self.ip.next_proto_id = 17 # UDP
        self.ip.hdr_checksum = 0 # DPDK can offload
        self.ip.src_addr = self.ip_to_int(src_ip)
        self.ip.dst_addr = self.ip_to_int(dst_ip)

        self.udp = udp_hdr()
        self.udp.src_port = ((src_port & 0xFF) << 8) | (src_port >> 8)
        self.udp.dst_port = ((dst_port & 0xFF) << 8) | (dst_port >> 8)
        self.udp.dgram_len = 8 + self.payload_len
        self.udp.dgram_len = ((self.udp.dgram_len & 0xFF) << 8) | (self.udp.dgram_len >> 8)
        self.udp.dgram_cksum = 0 # optional for IPv4

        self.payload = b'X' * self.payload_len

    @staticmethod
    def ip_to_int(ip_str):
        o = list(map(int, ip_str.split('.')))
        return (o[0] << 24) | (o[1] << 16) | (o[2] << 8) | o[3]

    def fill_mbuf(self, mbuf):
        """Copy template into DPDK mbuf"""
        ptr = rte_mbuf.mbuf_to_ptr(mbuf)
        ctypes.memmove(ptr, bytes(self.eth), ctypes.sizeof(self.eth))
        ctypes.memmove(ptr + 14, bytes(self.ip), ctypes.sizeof(self.ip))
        ctypes.memmove(ptr + 14 + 20, bytes(self.udp), ctypes.sizeof(self.udp))
        ctypes.memmove(ptr + 14 + 20 + 8, self.payload, len(self.payload))
        mbuf.data_len = self.pkt_size
        mbuf.pkt_len = self.pkt_size

def lcore_tx_loop(port_id, queue_id, mempool, template, stats_counter, duration):
    """TX loop pinned to one lcore. This is where we hit line rate"""
    print(f"Lcore {rte_eal.lcore_id()} starting TX on port {port_id} queue {queue_id}")

    # Pre-allocate burst of mbufs
    BURST_SIZE = 32
    pkts = (ctypes.POINTER(rte_mbuf.mbuf) * BURST_SIZE)()

    # Fill them once, then just reuse. NIC does the DMA.
    for i in range(BURST_SIZE):
        mbuf = rte_mempool.get(mempool)
        if not mbuf:
            raise RuntimeError("mempool empty")
        template.fill_mbuf(mbuf)
        pkts[i] = mbuf

    start = time.time()
    last_stats = time.time()
    tx_total = 0

    # Main poll loop: no syscalls, no interrupts
    while time.time() - start < duration:
        # Send burst
        nb_tx = rte_ethdev.tx_burst(port_id, queue_id, pkts, BURST_SIZE)
        tx_total += nb_tx
        stats_counter.value += nb_tx

        # If not all sent, NIC ring is full. Spin and retry.
        # In practice at 100G, NIC drains faster than we can fill

        if time.time() - last_stats > 1.0:
            last_stats = time.time()

    print(f"Lcore {rte_eal.lcore_id()} done: {tx_total} pkts")

def main():
    parser = argparse.ArgumentParser(description="DPDK 100Gbps packet generator")
    parser.add_argument('--port', type=int, default=0, help='DPDK port id')
    parser.add_argument('--dst-mac', required=True, help='Dest MAC, e.g. aa:bb:cc:dd:ee:ff')
    parser.add_argument('--src-mac', default='02:00:00:00:00:01', help='Src MAC')
    parser.add_argument('--dst-ip', default='192.168.1.2', help='Dest IP')
    parser.add_argument('--src-ip', default='192.168.1.1', help='Src IP')
    parser.add_argument('--dst-port', type=int, default=1234)
    parser.add_argument('--src-port', type=int, default=5678)
    parser.add_argument('--size', type=int, default=64, help='Packet size bytes, min 64')
    parser.add_argument('--queues', type=int, default=4, help='TX queues = lcores to use')
    parser.add_argument('--duration', type=int, default=10, help='Seconds to run')
    args = parser.parse_args()

    if os.geteuid()!= 0:
        print("Must run as root")
        sys.exit(1)

    # 1. Init EAL. -l = lcore list. Use cores 1-N for TX, 0 for main
    lcore_list = ','.join(str(i) for i in range(args.queues + 1))
    eal_args = ['python', '-l', lcore_list, '-n', '4', '--', '--no-huge']
    if rte_eal.init(eal_args) < 0:
        raise RuntimeError("EAL init failed")

    print(f"EAL init done. lcores: {rte_eal.lcore_count()}")

    port_id = args.port
    if not rte_ethdev.is_valid_port(port_id):
        raise RuntimeError(f"Port {port_id} invalid")

    # 2. Configure port: 1 RX queue, N TX queues
    port_conf = rte_ethdev.conf()
    port_conf.rxmode.mq_mode = rte_ethdev.RSS
    port_conf.txmode.mq_mode = rte_ethdev.NONE
    port_conf.txmode.offloads = rte_ethdev.TX_OFFLOAD_IPV4_CKSUM | rte_ethdev.TX_OFFLOAD_UDP_CKSUM

    if rte_ethdev.configure(port_id, 1, args.queues, port_conf) < 0:
        raise RuntimeError("Port configure failed")

    # 3. Setup TX queues
    for q in range(args.queues):
        if rte_ethdev.tx_queue_setup(port_id, q, 4096, None) < 0:
            raise RuntimeError(f"TX queue {q} setup failed")

    # 4. Create mbuf pool: enough for all queues
    MBUF_CACHE = 512
    NB_MBUF = 16384 * args.queues
    mp = rte_mempool.create("pkt_pool", NB_MBUF, 2048, MBUF_CACHE, 0, None, None, None)
    if not mp:
        raise RuntimeError("mempool create failed")

    # 5. Start port
    if rte_ethdev.start(port_id) < 0:
        raise RuntimeError("Port start failed")
    rte_ethdev.promiscuous_enable(port_id)

    link = rte_ethdev.link_get_nowait(port_id)
    print(f"Port {port_id} link: {link.link_speed} Mbps, duplex {link.link_duplex}")
    if link.link_speed < 100000:
        print("WARNING: Link is not 100G, you won't hit 100Gbps")

    # 6. Build packet template
    tmpl = PacketTemplate(args.src_mac, args.dst_mac, args.src_ip, args.dst_ip,
                          args.src_port, args.dst_port, args.size)

    # 7. Launch TX on each lcore
    stats = Value('Q', 0) # shared counter
    procs = []
    for q in range(args.queues):
        lcore_id = q + 1 # lcore 0 is main
        p = Process(target=lcore_tx_loop, args=(port_id, q, mp, tmpl, stats, args.duration))
        p.start()
        procs.append(p)

    # 8. Stats loop on main lcore
    start = time.time()
    last_pkts = 0
    while time.time() - start < args.duration + 1:
        time.sleep(1)
        cur_pkts = stats.value
        pps = cur_pkts - last_pkts
        gbps = pps * args.size * 8 / 1e9
        print(f"Rate: {pps/1e6:.2f} Mpps, {gbps:.2f} Gbps, total: {cur_pkts/1e6:.1f} Mpkts")
        last_pkts = cur_pkts

    for p in procs:
        p.join()

    rte_ethdev.stop(port_id)
    rte_eal.cleanup()
    print("Done")

if __name__ == "__main__":
    main()