#!/usr/bin/env python3
import sys
import lief
from capstone import *
from capstone.x86 import *
from capstone.arm64 import *
from capstone.arm import *

# Gadget settings
MAX_GADGET_LEN = 6 # max instructions in a gadget
GADGET_END_INS = { # instructions that can end a gadget
    "x86": [X86_INS_RET, X86_INS_RETF, X86_INS_RETFQ],
    "x64": [X86_INS_RET, X86_INS_RETF, X86_INS_RETFQ],
    "arm": [ARM_INS_BX, ARM_INS_POP], # pop {pc} etc
    "arm64": [ARM64_INS_RET],
}

def get_cs_arch(binary):
    """Return capstone arch+mode for the binary"""
    arch = binary.header.machine_type
    if arch == lief.ELF.ARCH.x86_64 or arch == lief.MachO.CPU_TYPES.X86_64:
        return CS_ARCH_X86, CS_MODE_64
    elif arch == lief.ELF.ARCH.i386 or arch == lief.MachO.CPU_TYPES.X86:
        return CS_ARCH_X86, CS_MODE_32
    elif arch == lief.ELF.ARCH.ARM64 or arch == lief.MachO.CPU_TYPES.ARM64:
        return CS_ARCH_ARM64, CS_MODE_ARM
    elif arch == lief.ELF.ARCH.ARM:
        return CS_ARCH_ARM, CS_MODE_ARM
    else:
        raise ValueError(f"Unsupported arch: {arch}")

def find_ret_offsets(data, arch_name):
    """Find all potential 'ret' bytes to use as gadget endpoints"""
    if arch_name in ["x86", "x64"]:
        return [i for i, b in enumerate(data) if b == 0xC3] # ret
    elif arch_name == "arm64":
        # ret = 0xC0035FD6, little endian
        ret_bytes = b'\xC0\x03\x5F\xD6'
        return [i for i in range(len(data) - 3) if data[i:i+4] == ret_bytes]
    elif arch_name == "arm":
        # bx lr = 0x1EFF2FE1, thumb: pop {pc} is harder
        ret_bytes = b'\x1E\xFF\x2F\xE1'
        return [i for i in range(len(data) - 3) if data[i:i+4] == ret_bytes]
    return []

def find_gadgets(binary_path):
    binary = lief.parse(binary_path)
    if binary is None:
        print(f"Failed to parse {binary_path}")
        return

    try:
        cs_arch, cs_mode = get_cs_arch(binary)
    except ValueError as e:
        print(e)
        return

    md = Cs(cs_arch, cs_mode)
    md.detail = True
    arch_name = "x64" if cs_mode == CS_MODE_64 else "x86" if cs_arch == CS_ARCH_X86 else "arm64" if cs_arch == CS_ARCH_ARM64 else "arm"

    print(f"Binary: {binary_path}")
    print(f"Arch: {arch_name}, Format: {binary.format}")
    print(f"Scanning executable sections...\n")

    gadgets = set()

    for section in binary.sections:
        if not section.has(lief.ELF.SECTION_FLAGS.EXECINSTR) and not isinstance(binary, lief.MachO.Binary):
            if isinstance(binary, lief.MachO.Binary) and section.type!= lief.MachO.SECTION_TYPES.TEXT:
                continue
            elif isinstance(binary, lief.ELF.Binary):
                continue

        data = bytes(section.content)
        base_addr = section.virtual_address
        ret_offsets = find_ret_offsets(data, arch_name)

        for ret_off in ret_offsets:
            # Look backwards from ret for gadget start
            for start_off in range(max(0, ret_off - MAX_GADGET_LEN * 4), ret_off + 1):
                gadget_bytes = data[start_off:ret_off + 4] # +4 to include ret itself
                addr = base_addr + start_off

                insns = list(md.disasm(gadget_bytes, addr))
                if not insns:
                    continue

                # Valid gadget: ends with ret, reasonable length, no bad insns
                last_ins = insns[-1]
                if last_ins.id not in GADGET_END_INS.get(arch_name, []):
                    continue
                if len(insns) > MAX_GADGET_LEN:
                    continue
                if any(i.mnemonic.startswith("j") or i.mnemonic in ["call", "syscall"] for i in insns[:-1]):
                    continue # avoid branches in middle

                gadget_str = " ; ".join(f"{i.mnemonic} {i.op_str}".strip() for i in insns)
                gadgets.add((addr, gadget_str))

    # Print unique gadgets sorted by address
    print(f"Found {len(gadgets)} unique gadgets:")
    for addr, gadget in sorted(gadgets):
        print(f"0x{addr:x}: {gadget}")

if __name__ == "__main__":
    if len(sys.argv)!= 2:
        print(f"Usage: {sys.argv[0]} <binary_path>")
        sys.exit(1)
    find_gadgets(sys.argv[1])