"""
205_columnar_storage.py - Parquet-style columnar file format reader/writer

Columnar layout: metadata + column chunks with dict encoding + RLE.
Supports int64, string, bool, nulls. Read by column for analytics.
Run: python 205_columnar_storage.py
"""
import struct
import json
from typing import List, Dict, Any, Tuple
from collections import defaultdict

MAGIC = b'COL1' # file magic
VERSION = 1

# --- 1. Encodings ---
def encode_dict_rle(values: List[Any]) -> Tuple[bytes, bytes]:
    """Dict encode + RLE: [dict][rle_codes]. Good for low cardinality."""
    uniq = []
    idx_map = {}
    codes = []
    for v in values:
        if v not in idx_map:
            idx_map[v] = len(uniq)
            uniq.append(v)
        codes.append(idx_map[v])

    # Serialize dict: json for simplicity. Parquet uses Plain/BP
    dict_bytes = json.dumps(uniq, separators=(',', ':')).encode()
    dict_len = struct.pack('<I', len(dict_bytes))

    # RLE codes: varint-like. Here use uint8 if <256
    if len(uniq) < 256:
        code_bytes = bytes(codes)
        code_type = b'B'
    else:
        code_bytes = b''.join(struct.pack('<H', c) for c in codes)
        code_type = b'H'
    return dict_len + dict_bytes + code_type + code_bytes

def decode_dict_rle(buf: bytes, count: int) -> List[Any]:
    """Decode dict+RLE back to values."""
    off = 0
    dict_len = struct.unpack('<I', buf[off:off+4])[0]; off += 4
    uniq = json.loads(buf[off:off+dict_len].decode()); off += dict_len
    code_type = buf[off:off+1]; off += 1
    if code_type == b'B':
        codes = list(buf[off:off+count])
    else: # H
        codes = [struct.unpack('<H', buf[off+i*2:off+i*2+2])[0] for i in range(count)]
    return [uniq[c] for c in codes]

def encode_nulls(values: List[Any]) -> bytes:
    """Bitmap: 1 bit per value, 1=null. LSB first."""
    bits = 0
    out = bytearray()
    for i, v in enumerate(values):
        if v is None:
            bits |= 1 << (i % 8)
        if i % 8 == 7 or i == len(values) - 1:
            out.append(bits)
            bits = 0
    return bytes(out)

def decode_nulls(buf: bytes, count: int) -> List[bool]:
    nulls = []
    for i in range(count):
        byte_idx, bit_idx = i // 8, i % 8
        is_null = bool(buf[byte_idx] & (1 << bit_idx)) if byte_idx < len(buf) else False
        nulls.append(is_null)
    return nulls

# --- 2. Writer ---
class ColumnWriter:
    def __init__(self, path: str):
        self.path = path
        self.cols: Dict[str, List[Any]] = defaultdict(list)
        self.row_count = 0

    def write_row(self, row: Dict[str, Any]):
        for k, v in row.items():
            self.cols[k].append(v)
        self.row_count += 1

    def close(self):
        """Flush: [MAGIC][VERSION][meta_len][meta_json][col_chunks][MAGIC]"""
        with open(self.path, 'wb') as f:
            f.write(MAGIC)
            f.write(struct.pack('<I', VERSION))

            col_meta = {}
            col_blobs = []
            offset = 0

            for name, vals in self.cols.items():
                # Null bitmap
                null_buf = encode_nulls(vals)
                # Values with nulls filtered for dict encoding
                non_null = [v for v in vals if v is not None]
                data_buf = encode_dict_rle(non_null) if non_null else b''

                chunk = null_buf + data_buf
                col_blobs.append(chunk)
                col_meta[name] = {
                    "type": "mixed", "count": len(vals),
                    "null_offset": offset, "null_len": len(null_buf),
                    "data_offset": offset + len(null_buf),
                    "data_len": len(data_buf), "offset": offset, "len": len(chunk)
                }
                offset += len(chunk)

            # Metadata: row_count + column info
            meta = {"rows": self.row_count, "columns": col_meta}
            meta_buf = json.dumps(meta, separators=(',', ':')).encode()
            f.write(struct.pack('<I', len(meta_buf)))
            f.write(meta_buf)

            # Column data
            for blob in col_blobs: f.write(blob)
            f.write(MAGIC) # footer magic

# --- 3. Reader ---
class ColumnReader:
    def __init__(self, path: str):
        with open(self.path := path, 'rb') as f:
            assert f.read(4) == MAGIC
            ver = struct.unpack('<I', f.read(4))[0]
            meta_len = struct.unpack('<I', f.read(4))[0]
            self.meta = json.loads(f.read(meta_len).decode())
            self.data_start = f.tell()
            self._f = open(path, 'rb') # keep for column reads

    def rows(self) -> int: return self.meta["rows"]
    def columns(self) -> List[str]: return list(self.meta["columns"].keys())

    def read_column(self, name: str) -> List[Any]:
        """Read one column: nulls + dict_rle. Columnar = fast for analytics."""
        m = self.meta["columns"][name]
        self._f.seek(self.data_start + m["offset"])
        buf = self._f.read(m["len"])

        null_buf = buf[:m["null_len"]]
        data_buf = buf[m["null_len"]:]
        nulls = decode_nulls(null_buf, m["count"])

        # Decode non-nulls then re-insert nulls
        non_null_vals = decode_dict_rle(data_buf, sum(not n for n in nulls)) if data_buf else []
        vals = []
        it = iter(non_null_vals)
        for is_null in nulls:
            vals.append(None if is_null else next(it))
        return vals

    def close(self): self._f.close()

# --- 4. Demo ---
def demo():
    w = ColumnWriter("data.col")
    for i in range(1000):
        w.write_row({"id": i, "city": "NY" if i % 3 else "SF",
                     "active": i % 2 == 0, "score": None if i % 10 == 0 else i * 1.5})
    w.close()

    r = ColumnReader("data.col")
    print(f"Rows: {r.rows()}, Cols: {r.columns()}")
    cities = r.read_column("city")
    print(f"NY count: {sum(1 for c in cities if c=='NY')}")
    print(f"Null scores: {sum(1 for s in r.read_column('score') if s is None)}")
    r.close()

if __name__ == "__main__":
    demo()