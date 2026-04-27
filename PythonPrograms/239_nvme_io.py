#!/usr/bin/env python3
import sys
import os
import time
import ctypes
from pathlib import Path

# SPDK Python bindings are in spdk/python after build
sys.path.append('/path/to/spdk/python') # adjust to your SPDK path

try:
    import spdk
    from spdk.nvme import *
except ImportError:
    print("SPDK Python bindings not found. Build SPDK with --with-python")
    print("Then: export PYTHONPATH=/path/to/spdk/python:$PYTHONPATH")
    sys.exit(1)

def setup_spdk():
    """Init SPDK env, must be called once"""
    opts = spdk.env_opts()
    opts.name = "nvme_py"
    opts.shm_id = 0
    opts.mem_size = 512 # MB of hugepage memory for SPDK
    rc = spdk.env_init(opts)
    if rc!= 0:
        raise RuntimeError(f"spdk.env_init failed: {rc}")
    print("SPDK env initialized")

class NVMeDevice:
    def __init__(self, traddr: str):
        """
        traddr: PCIe address like '0000:01:00.0'
        Get it from `lspci | grep NVMe` or `spdk/scripts/setup.sh status`
        """
        self.traddr = traddr
        self.ctrlr = None
        self.ns = None
        self.qpair = None

    def attach(self):
        """Probe and attach to NVMe controller"""
        print(f"Attaching to NVMe at {self.traddr}")

        # Callback for each controller found
        def attach_cb(ctrlr):
            trid = ctrlr.get_transport_id()
            print(f"Found ctrlr: {trid.traddr}, {ctrlr.get_model_number()}")
            if trid.traddr == self.traddr:
                self.ctrlr = ctrlr
                return True # stop probing
            return False

        # Probe PCIe transport for NVMe devices
        if not spdk.nvme_probe(None, attach_cb, None):
            raise RuntimeError("No NVMe controller found")

        if not self.ctrlr:
            raise RuntimeError(f"Controller {self.traddr} not found. Did you run scripts/setup.sh?")

        print(f"Attached: {self.ctrlr.get_product_name()}")
        print(f"Serial: {self.ctrlr.get_serial_number()}")
        print(f"Namespaces: {self.ctrlr.get_num_ns()}")

        # Use namespace 1, most drives only have 1
        self.ns = self.ctrlr.get_ns(1)
        if not self.ns or not self.ns.is_active():
            raise RuntimeError("Namespace 1 not active")

        size_bytes = self.ns.get_size()
        block_size = self.ns.get_sector_size()
        print(f"NS1: {size_bytes / 1e9:.1f} GB, block size: {block_size}B")

        # Allocate IO queue pair
        self.qpair = self.ctrlr.alloc_io_qpair()
        if not self.qpair:
            raise RuntimeError("Failed to alloc qpair")
        print("IO qpair allocated")

    def read_lba(self, lba: int, lba_count: int = 1) -> bytes:
        """Read LBAs from device. Returns bytes"""
        if not self.qpair:
            raise RuntimeError("Not attached")

        block_size = self.ns.get_sector_size()
        buf_size = block_size * lba_count
        # SPDK DMA memory must be allocated specially
        buf = spdk.dma_malloc(buf_size, block_size)
        if not buf:
            raise RuntimeError("dma_malloc failed")

        # Async read, but we wait for completion
        completed = [False]
        def read_complete(args, cpl):
            if spdk.nvme_cpl_is_error(cpl):
                raise RuntimeError(f"NVMe read failed: status {cpl.status.sc}")
            completed[0] = True

        rc = self.ns.cmd_read(buf, lba, lba_count, read_complete, None, 0)
        if rc!= 0:
            spdk.dma_free(buf)
            raise RuntimeError(f"nvme_cmd_read submit failed: {rc}")

        # Poll for completion
        while not completed[0]:
            self.qpair.process_completions()

        data = ctypes.string_at(buf, buf_size)
        spdk.dma_free(buf)
        return data

    def write_lba(self, lba: int, data: bytes):
        """Write data to LBA. Must be multiple of block size"""
        block_size = self.ns.get_sector_size()
        if len(data) % block_size!= 0:
            raise ValueError(f"Data len {len(data)} not multiple of block size {block_size}")

        lba_count = len(data) // block_size
        buf = spdk.dma_malloc(len(data), block_size)
        if not buf:
            raise RuntimeError("dma_malloc failed")

        ctypes.memmove(buf, data, len(data))

        completed = [False]
        def write_complete(args, cpl):
            if spdk.nvme_cpl_is_error(cpl):
                raise RuntimeError(f"NVMe write failed: status {cpl.status.sc}")
            completed[0] = True

        rc = self.ns.cmd_write(buf, lba, lba_count, write_complete, None, 0)
        if rc!= 0:
            spdk.dma_free(buf)
            raise RuntimeError(f"nvme_cmd_write submit failed: {rc}")

        while not completed[0]:
            self.qpair.process_completions()
        spdk.dma_free(buf)

    def benchmark_latency(self, lba=0, iters=10000):
        """Measure raw read latency"""
        print(f"\nBenchmarking latency: {iters} reads at LBA {lba}")
        latencies = []
        for i in range(iters):
            t0 = time.perf_counter()
            _ = self.read_lba(lba, 1)
            t1 = time.perf_counter()
            latencies.append((t1 - t0) * 1e6) # us

        latencies.sort()
        p50 = latencies[int(iters * 0.5)]
        p99 = latencies[int(iters * 0.99)]
        avg = sum(latencies) / iters
        print(f"Latency us: avg={avg:.1f}, p50={p50:.1f}, p99={p99:.1f}, min={latencies[0]:.1f}")

    def detach(self):
        """Cleanup"""
        if self.qpair:
            self.ctrlr.free_io_qpair(self.qpair)
        if self.ctrlr:
            spdk.nvme_detach(self.ctrlr)
        print("Detached")

def main():
    if os.geteuid()!= 0:
        print("Must run as root for PCI access")
        sys.exit(1)

    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <PCI_ADDR>")
        print("Example: sudo python 239_nvme_io.py 0000:01:00.0")
        print("\nFind your NVMe: lspci | grep NVMe")
        print("Bind it first: sudo /path/to/spdk/scripts/setup.sh")
        sys.exit(1)

    pci_addr = sys.argv[1]
    setup_spdk()
    dev = NVMeDevice(pci_addr)

    try:
        dev.attach()
        # Read LBA 0 and show first 64 bytes
        data = dev.read_lba(0, 1)
        print(f"LBA 0 first 64B: {data[:64].hex()}")

        # Bench it
        dev.benchmark_latency(lba=0, iters=1000)

        # DANGER: uncomment to test writes. This will corrupt your filesystem!
        # dev.write_lba(1, b'A' * 4096)
        # print("Wrote to LBA 1")

    finally:
        dev.detach()

if __name__ == "__main__":
    main()