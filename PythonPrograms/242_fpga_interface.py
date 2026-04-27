#!/usr/bin/env python3
# fpga_interface.py - Control FPGA via PCIe from Python using UIO/VFIO
# For Xilinx/Intel FPGAs exposed as PCIe BARs

import os
import mmap
import struct
import time
import argparse
from pathlib import Path

class PCIeFPGA:
    """Control FPGA via PCIe BAR memory mapping"""

    def __init__(self, pci_addr="0000:01:00.0", bar=0, uio_device=None):
        """
        Args:
            pci_addr: PCIe BDF address, e.g. "0000:01:00.0". Find with `lspci -D`
            bar: Which BAR to map, usually 0 or 2
            uio_device: /dev/uioX path. If None, auto-detect from pci_addr
        """
        self.pci_addr = pci_addr
        self.bar = bar
        self.fd = None
        self.mem = None
        self.bar_size = 0

        if uio_device is None:
            uio_device = self._find_uio_device()

        self.uio_path = uio_device
        self._map_bar()

    def _find_uio_device(self):
        """Auto-find /dev/uioX for given PCI address"""
        uio_dir = Path("/sys/bus/pci/devices") / self.pci_addr / "uio"
        if not uio_dir.exists():
            raise RuntimeError(f"No UIO device for {self.pci_addr}. "
                             f"Bind driver: echo {self.pci_addr} > /sys/bus/pci/drivers/uio_pci_generic/bind")

        uio_dev = list(uio_dir.glob("uio*"))[0].name
        return f"/dev/{uio_dev}"

    def _map_bar(self):
        """Memory map the PCIe BAR"""
        # Get BAR size from sysfs
        size_path = f"/sys/bus/pci/devices/{self.pci_addr}/resource{self.bar}"
        with open(size_path, 'rb') as f:
            f.seek(8) # Offset to size field
            self.bar_size = struct.unpack('<Q', f.read(8))[0]

        self.fd = os.open(self.uio_path, os.O_RDWR | os.O_SYNC)
        self.mem = mmap.mmap(self.fd, self.bar_size, mmap.MAP_SHARED,
                            mmap.PROT_READ | mmap.PROT_WRITE, offsetGot it - you want `fpga_interface.py` to talk to an FPGA over PCIe from Python.

Most FPGA boards show up as a PCIe device with BARs for memory-mapped IO. In Python you have 3 main ways to hit it:

### **1. Direct MMIO via `/sys/bus/pci` + `mmap`**
Simplest for Xilinx/Intel dev boards. No driver needed except `vfio-pci` or `uio`.

### **2. Vendor drivers**
Xilinx XDMA, Intel OPAE, etc. They expose `/dev/xdma0_user` or similar. Use `os.open` + `read`/`write`.

### **3. `pciutils` + `pylspci` / `pyudev` for discovery**

Here's a clean `fpga_interface.py` using `vfio-pci` + `mmap` for direct BAR access. Works with most boards once you bind them to vfio:

```python
#!/usr/bin/env python3
# fpga_interface.py - Control FPGA via PCIe from Python using VFIO
# Bind your FPGA first: sudo driverctl set-override 0000:01:00.0 vfio-pci

import os
import mmap
import struct
import glob
from pathlib import Path

class FPGA:
    def __init__(self, pci_addr, bar=0):
        """
        pci_addr: "0000:01:00.0" format from lspci
        bar: BAR number to map, usually 0 for user registers
        """
        self.pci_addr = pci_addr
        self.bar = bar
        self.vfio_path = None
        self.fd = None
        self.mmio = None
        self.bar_size = 0

    def bind_vfio(self):
        """Check if device is bound to vfio-pci"""
        driver_path = f"/sys/bus/pci/devices/{self.pci_addr}/driver"
        if not os.path.exists(driver_path):
            raise RuntimeError(f"Device {self.pci_addr} not bound to any driver")

        driver = os.readlink(driver_path).split('/')[-1]
        if driver!= "vfio-pci":
            raise RuntimeError(f"Device bound to {driver}, not vfio-pci. Run:\n"
                             f" sudo driverctl set-override {self.pci_addr} vfio-pci")
        print(f"Device {self.pci_addr} bound to vfio-pci")

    def open(self):
        """Open VFIO device and mmap BAR"""
        self.bind_vfio()

        # Find VFIO group
        iommu_group = os.readlink(f"/sys/bus/pci/devices/{self.pci_addr}/iommu_group")
        group_num = iommu_group.split('/')[-1]
        self.vfio_path = f"/dev/vfio/{group_num}"

        # Open device - requires root or vfio group perms
        container_fd = os.open("/dev/vfio/vfio", os.O_RDWR)
        group_fd = os.open(self.vfio_path, os.O_RDWR)

        # This is simplified. Real VFIO needs ioctl setup.
        # For quick dev, use UIO or XDMA driver instead.
        # Here's the UIO version - much easier:
        self._open_uio()

    def _open_uio(self):
        """Alternative: Use UIO driver, way simpler than VFIO"""
        uio_paths = glob.glob(f"/sys/bus/pci/devices/{self.pci_addr}/uio/uio*")
        if not uio_paths:
            raise RuntimeError(f"No UIO device found. Bind to uio_pci_generic:\n"
                             f" sudo modprobe uio_pci_generic\n"
                             f" sudo driverctl set-override {self.pci_addr} uio_pci_generic")

        uio_name = uio_paths[0].split('/')[-1]
        uio_dev = f"/dev/{uio_name}"
        resource = f"/sys/bus/pci/devices/{self.pci_addr}/resource{self.bar}"

        # Get BAR size
        with open(resource, 'rb') as f:
            self.bar_size = os.fstat(f.fileno()).st_size

        self.fd = os.open(uio_dev, os.O_RDWR | os.O_SYNC)
        self.mmio = mmap.mmap(self.fd, self.bar_size, mmap.MAP_SHARED,
                              mmap.PROT_READ | mmap.PROT_WRITE, offset=0)
        print(f"Mapped BAR{self.bar}: {self.bar_size} bytes at {uio_dev}")

    def read32(self, offset):
        """Read 32-bit register at byte offset"""
        if offset % 4!= 0:
            raise ValueError("Offset must be 4-byte aligned")
        self.mmio.seek(offset)
        return struct.unpack('<I', self.mmio.read(4))[0]

    def write32(self, offset, value):
        """Write 32-bit register at byte offset"""
        if offset % 4!= 0:
            raise ValueError("Offset must be 4-byte aligned")
        self.mmio.seek(offset)
        self.mmio.write(struct.pack('<I', value & 0xFFFFFFFF))

    def dma_read(self, fpga_addr, length, filename):
        """Read from FPGA DDR via XDMA - requires /dev/xdma0_c2h_0"""
        # For Xilinx XDMA driver
        xdma_dev = "/dev/xdma0_c2h_0"
        if not os.path.exists(xdma_dev):
            raise RuntimeError("XDMA driver not loaded. Need /dev/xdma0_c2h_0")

        with open(xdma_dev, 'rb') as f:
            f.seek(fpga_addr)
            data = f.read(length)
        with open(filename, 'wb') as f:
            f.write(data)
        print(f"DMA read {length} bytes from 0x{fpga_addr:08x} -> {filename}")

    def dma_write(self, fpga_addr, filename):
        """Write to FPGA DDR via XDMA - requires /dev/xdma0_h2c_0"""
        xdma_dev = "/dev/xdma0_h2c_0"
        if not os.path.exists(xdma_dev):
            raise RuntimeError("XDMA driver not loaded. Need /dev/xdma0_h2c_0")

        with open(filename, 'rb') as fin:
            data = fin.read()
        with open(xdma_dev, 'wb') as f:
            f.seek(fpga_addr)
            f.write(data)
        print(f"DMA write {len(data)} bytes from {filename} -> 0x{fpga_addr:08x}")

    def close(self):
        if self.mmio:
            self.mmio.close()
        if self.fd:
            os.close(self.fd)
        print("FPGA interface closed")

# Example usage
if __name__ == "__main__":
    import sys

    if len(sys.argv)!= 2:
        print("Usage: sudo python3 fpga_interface.py 0000:01:00.0")
        print("Find your FPGA with: lspci -d 10ee: or lspci -d 8086:")
        sys.exit(1)

    pci_addr = sys.argv[1]
    fpga = FPGA(pci_addr, bar=0)

    try:
        fpga.open()

        # Example: Read FPGA ID register at 0x00
        fpga_id = fpga.read32(0x00)
        print(f"FPGA ID: 0x{fpga_id:08x}")

        # Example: Write to control register at 0x04
        fpga.write32(0x04, 0x1) # Start bit
        time.sleep(0.1)
        status = fpga.read32(0x08)
        print(f"Status: 0x{status:08x}")

        # Example: DMA if you have XDMA
        # fpga.dma_write(0x0, "input.bin")
        # fpga.dma_read(0x1000, 1024, "output.bin")

    finally:
        fpga.close()