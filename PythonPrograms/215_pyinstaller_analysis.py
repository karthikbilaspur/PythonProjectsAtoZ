#!/usr/bin/env python3
import os
import sys
import struct
import zlib
import marshal
import importlib.util
from pathlib import Path
import argparse
import shutil

try:
    import pyinstxtractor_ng
    import uncompyle6
    import xdis
except ImportError as e:
    print(f"Missing dep: {e}. Run: pip install pyinstxtractor-ng uncompyle6 xdis")
    sys.exit(1)

# PyInstaller CArchive magic + format
MAGIC = b'MEI\x0C\x0B\x0A\x0B\x0E'
PKG_ITEM_BINARY = b'b'
PKG_ITEM_DEPENDENCY = b'd'
PKG_ITEM_PYZ = b'z'

class PyiArchive:
    """Parse PyInstaller CArchive TOC manually if pyinstxtractor fails"""
    def __init__(self, path: Path):
        self.path = path
        self.data = path.read_bytes()
        self.toc = []
        self._find_archive()

    def _find_archive(self):
        # PyInstaller appends CArchive to end of exe
        pos = self.data.rfind(MAGIC)
        if pos == -1:
            raise ValueError("PyInstaller MAGIC not found. Not a PyInstaller bundle?")
        self.archive_start = pos
        self._parse_toc(pos + len(MAGIC))

    def _parse_toc(self, offset: int):
        # struct: <i i i i i i> = length, toc, toc_len, pyver, pylib
        header = struct.unpack_from('<6i', self.data, offset)
        toc_pos = self.archive_start + header[1]
        toc_size = header[2]
        self.pyver = header[3]

        pos = toc_pos
        while pos < toc_pos + toc_size:
            entry_size, name_len = struct.unpack_from('<i i', self.data, pos)
            pos += 8
            name = self.data[pos:pos+name_len].decode()
            pos += name_len
            type_code = self.data[pos:pos+1]
            pos += 1
            offset, length = struct.unpack_from('<qq', self.data, pos)
            pos += 16
            self.toc.append({
                'name': name,
                'type': type_code,
                'offset': self.archive_start + offset,
                'length': length
            })

    def extract_all(self, out_dir: Path):
        out_dir.mkdir(exist_ok=True)
        for entry in self.toc:
            data = self.data[entry['offset']:entry['offset'] + entry['length']]
            # Decompress if needed
            if data.startswith(b'\x78\x9c') or data.startswith(b'\x78\xda'):
                try: data = zlib.decompress(data)
                except: pass
            out_path = out_dir / entry['name'].replace('\\', '/')
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_bytes(data)
            print(f"Extracted: {entry['name']} [{entry['length']} bytes]")
        return out_dir

def extract_with_pyinstxtractor(exe_path: Path, out_dir: Path):
    """Use pyinstxtractor-ng for modern bundles"""
    print(f"Running pyinstxtractor-ng on {exe_path}")
    # pyinstxtractor-ng is a module we can import
    extractor = pyinstxtractor_ng.PyInstxtractor(str(exe_path))
    if extractor.extract():
        # Moves files to exe_path + "_extracted"
        extracted = exe_path.parent / (exe_path.name + "_extracted")
        if extracted.exists():
            shutil.move(extracted, out_dir)
            return out_dir
    raise RuntimeError("pyinstxtractor-ng failed")

def find_pyz_and_pycs(folder: Path):
    pyz_files = list(folder.rglob('*.pyz')) + list(folder.rglob('PYZ-*'))
    pyc_files = list(folder.rglob('*.pyc'))
    return pyz_files, pyc_files

def unpack_pyz(pyz_path: Path, out_dir: Path):
    """PYZ is a marshal dump of (toc, code_objects)"""
    print(f"Unpacking PYZ: {pyz_path}")
    data = pyz_path.read_bytes()
    try:
        toc, code_objects = marshal.loads(data)
    except:
        # PyInstaller 5+ uses zlib + marshal
        try:
            data = zlib.decompress(data)
            toc, code_objects = marshal.loads(data)
        except Exception as e:
            print(f"Failed to unpack PYZ: {e}")
            return

    out_dir.mkdir(exist_ok=True)
    for name, (is_pkg, offset, length) in toc.items():
        co = code_objects[offset]
        pyc_path = out_dir / (name.replace('.', '/') + ('/__init__.pyc' if is_pkg else '.pyc'))
        pyc_path.parent.mkdir(parents=True, exist_ok=True)
        # Write.pyc with header: magic + timestamp + size
        pyver = xdis.magics.sysinfo[0:2] # current python version
        magic = importlib.util.MAGIC_NUMBER
        header = magic + b'\x00\x00\x00\x00' + struct.pack('<I', co.co_code.__sizeof__())
        pyc_path.write_bytes(header + marshal.dumps(co))
        print(f" PYZ -> {pyc_path}")

def decompile_pyc(pyc_path: Path, out_dir: Path):
    """Decompile.pyc to.py using uncompyle6"""
    try:
        py_path = out_dir / (pyc_path.stem + ".decompiled.py")
        with open(py_path, 'w') as out:
            uncompyle6.decompile_file(str(pyc_path), outstream=out)
        print(f"Decompiled: {pyc_path.name} -> {py_path.name}")
        return py_path
    except Exception as e:
        print(f"Decompile failed for {pyc_path.name}: {e}")
        return None

def analyze_strings(file_path: Path):
    """Pull ASCII/Unicode strings for quick IOC scan"""
    data = file_path.read_bytes()
    strings = []
    current = b''
    for b in data:
        if 32 <= b <= 126:
            current += bytes([b])
        else:
            if len(current) > 4:
                strings.append(current.decode('ascii', errors='ignore'))
            current = b''
    return strings

def main():
    parser = argparse.ArgumentParser(description="Reverse engineer PyInstaller bundle")
    parser.add_argument("exe", type=Path, help="PyInstaller.exe or ELF")
    parser.add_argument("-o", "--out", type=Path, default=Path("pyi_unpack"), help="Output dir")
    parser.add_argument("--strings", action="store_true", help="Dump strings from main exe")
    args = parser.parse_args()

    args.out.mkdir(exist_ok=True)
    extract_dir = args.out / "extracted"

    # Step 1: Extract CArchive
    try:
        extract_with_pyinstxtractor(args.exe, extract_dir)
    except Exception as e:
        print(f"pyinstxtractor failed: {e}. Trying manual parser...")
        PyiArchive(args.exe).extract_all(extract_dir)

    # Step 2: Find PYZ and pyc files
    pyz_files, pyc_files = find_pyz_and_pycs(extract_dir)
    print(f"\nFound {len(pyz_files)} PYZ, {len(pyc_files)} pyc files")

    # Step 3: Unpack PYZ
    pyc_dir = args.out / "pyc_files"
    for pyz in pyz_files:
        unpack_pyz(pyz, pyc_dir)
    # Also copy loose.pyc files
    for pyc in pyc_files:
        shutil.copy2(pyc, pyc_dir / pyc.name)

    # Step 4: Decompile
    decomp_dir = args.out / "source"
    decomp_dir.mkdir(exist_ok=True)
    for pyc in pyc_dir.rglob("*.pyc"):
        decompile_pyc(pyc, decomp_dir)

    # Step 5: Optional strings
    if args.strings:
        print("\n=== Strings in main exe ===")
        for s in analyze_strings(args.exe)[:100]: # first 100
            if any(k in s.lower() for k in ['http', 'key', 'pass', 'token', 'bot', 'cmd']):
                print(s)

    print(f"\nDone. Check {args.out}")
    print(f"Extracted files: {extract_dir}")
    print(f"Decompiled.py: {decomp_dir}")

if __name__ == "__main__":
    main()