#!/usr/bin/env python3
import struct
import sys
from enum import IntEnum
from typing import List, Tuple, Dict, Any, Callable
from dataclasses import dataclass

class ValType(IntEnum):
    I32 = 0x7F
    I64 = 0x7E
    F32 = 0x7D
    F64 = 0x7C

class Opcode(IntEnum):
    UNREACHABLE = 0x00
    NOP = 0x01
    BLOCK = 0x02
    LOOP = 0x03
    IF = 0x04
    ELSE = 0x05
    END = 0x0B
    BR = 0x0C
    BR_IF = 0x0D
    RETURN = 0x0F
    CALL = 0x10
    DROP = 0x1A
    SELECT = 0x1B
    LOCAL_GET = 0x20
    LOCAL_SET = 0x21
    LOCAL_TEE = 0x22
    I32_CONST = 0x41
    I32_EQZ = 0x45
    I32_EQ = 0x46
    I32_NE = 0x47
    I32_LT_S = 0x48
    I32_GT_S = 0x4A
    I32_ADD = 0x6A
    I32_SUB = 0x6B
    I32_MUL = 0x6C
    I32_DIV_S = 0x6D
    I32_REM_S = 0x6F
    I32_AND = 0x71
    I32_OR = 0x72
    I32_XOR = 0x73

@dataclass
class FuncType:
    params: List[ValType]
    results: List[ValType]

@dataclass
class Function:
    type_idx: int
    locals: List[ValType]
    body: bytes
    name: str = ""

class WasmModule:
    def __init__(self, wasm_bytes: bytes):
        self.types: List[FuncType] = []
        self.funcs: List[Function] = []
        self.exports: Dict[str, int] = {} # name -> func_idx
        self.imports: List[Tuple[str, str, int]] = [] # module, name, type_idx
        self._parse(wasm_bytes)

    def _read_leb128_u(self, data: bytes, offset: int) -> Tuple[int, int]:
        result, shift, i = 0, 0, offset
        while True:
            byte = data[i]
            i += 1
            result |= (byte & 0x7F) << shift
            if not (byte & 0x80):
                break
            shift += 7
        return result, i

    def _read_leb128_s(self, data: bytes, offset: int) -> Tuple[int, int]:
        result, shift, i = 0, 0, offset
        while True:
            byte = data[i]
            i += 1
            result |= (byte & 0x7F) << shift
            shift += 7
            if not (byte & 0x80):
                break
        if byte & 0x40:
            result |= ~0 << shift # sign extend
        return result, i

    def _read_string(self, data: bytes, offset: int) -> Tuple[str, int]:
        length, offset = self._read_leb128_u(data, offset)
        s = data[offset:offset+length].decode('utf-8')
        return s, offset + length

    def _read_valtype(self, data: bytes, offset: int) -> Tuple[ValType, int]:
        return ValType(data[offset]), offset + 1

    def _parse(self, data: bytes):
        if data[:4]!= b'\x00asm':
            raise ValueError("Invalid WASM magic")
        if data[4:8]!= b'\x01\x00\x00\x00':
            raise ValueError("Only WASM v1 supported")

        offset = 8
        func_section = []

        while offset < len(data):
            section_id = data[offset]
            offset += 1
            size, offset = self._read_leb128_u(data, offset)
            sec_end = offset + size

            if section_id == 1: # Type section
                count, offset = self._read_leb128_u(data, offset)
                for _ in range(count):
                    if data[offset]!= 0x60: raise ValueError("Bad functype")
                    offset += 1
                    p_count, offset = self._read_leb128_u(data, offset)
                    params = []
                    for _ in range(p_count):
                        vt, offset = self._read_valtype(data, offset)
                        params.append(vt)
                    r_count, offset = self._read_leb128_u(data, offset)
                    results = []
                    for _ in range(r_count):
                        vt, offset = self._read_valtype(data, offset)
                        results.append(vt)
                    self.types.append(FuncType(params, results))

            elif section_id == 2: # Import section
                count, offset = self._read_leb128_u(data, offset)
                for _ in range(count):
                    mod, offset = self._read_string(data, offset)
                    name, offset = self._read_leb128_u(data, offset)
                    name, offset = self._read_string(data, offset)
                    kind = data[offset]; offset += 1
                    if kind == 0x00: # func
                        type_idx, offset = self._read_leb128_u(data, offset)
                        self.imports.append((mod, name, type_idx))
                    else:
                        raise NotImplementedError("Only func imports supported")

            elif section_id == 3: # Function section
                count, offset = self._read_leb128_u(data, offset)
                for _ in range(count):
                    type_idx, offset = self._read_leb128_u(data, offset)
                    func_section.append(type_idx)

            elif section_id == 7: # Export section
                count, offset = self._read_leb128_u(data, offset)
                for _ in range(count):
                    name, offset = self._read_string(data, offset)
                    kind = data[offset]; offset += 1
                    idx, offset = self._read_leb128_u(data, offset)
                    if kind == 0x00: # func
                        self.exports[name] = idx

            elif section_id == 10: # Code section
                count, offset = self._read_leb128_u(data, offset)
                for i in range(count):
                    f_size, offset = self._read_leb128_u(data, offset)
                    f_end = offset + f_size
                    local_count, offset = self._read_leb128_u(data, offset)
                    locals = []
                    for _ in range(local_count):
                        n, offset = self._read_leb128_u(data, offset)
                        vt, offset = self._read_valtype(data, offset)
                        locals.extend([vt] * n)
                    body = data[offset:f_end]
                    if body[-1]!= Opcode.END: raise ValueError("Func must end with END")
                    self.funcs.append(Function(func_section[i], locals, body[:-1]))
                    offset = f_end
            else:
                offset = sec_end # skip unknown sections

class WasmInstance:
    def __init__(self, module: WasmModule, imports: Dict[str, Dict[str, Callable]] = None):
        self.module = module
        self.imported_funcs = []
        self.imports = imports or {}

        for mod_name, name, type_idx in module.imports:
            if mod_name not in self.imports or name not in self.imports[mod_name]:
                raise ImportError(f"Missing import {mod_name}.{name}")
            self.imported_funcs.append(self.imports[mod_name][name])

    def call(self, name: str, *args) -> Any:
        if name not in self.module.exports:
            raise NameError(f"Function {name} not exported")
        func_idx = self.module.exports[name]
        return self._call_func(func_idx, list(args))

    def _call_func(self, func_idx: int, args: List[int]) -> Any:
        if func_idx < len(self.imported_funcs):
            return self.imported_funcs[func_idx](*args)

        func = self.module.funcs[func_idx - len(self.imported_funcs)]
        ftype = self.module.types[func.type_idx]

        if len(args)!= len(ftype.params):
            raise TypeError(f"Expected {len(ftype.params)} args, got {len(args)}")

        locals = args + [0] * len(func.locals) # init locals to 0
        stack = []
        pc = 0
        code = func.body

        def read_u32():
            nonlocal pc
            v, pc = self.module._read_leb128_u(code, pc)
            return v
        def read_s32():
            nonlocal pc
            v, pc = self.module._read_leb128_s(code, pc)
            return v

        while pc < len(code):
            op = code[pc]; pc += 1

            if op == Opcode.NOP:
                pass
            elif op == Opcode.I32_CONST:
                stack.append(read_s32())
            elif op == Opcode.LOCAL_GET:
                stack.append(locals[read_u32()])
            elif op == Opcode.LOCAL_SET:
                locals[read_u32()] = stack.pop()
            elif op == Opcode.LOCAL_TEE:
                locals[read_u32()] = stack[-1]
            elif op == Opcode.I32_ADD:
                b, a = stack.pop(), stack.pop()
                stack.append((a + b) & 0xFFFFFFFF)
            elif op == Opcode.I32_SUB:
                b, a = stack.pop(), stack.pop()
                stack.append((a - b) & 0xFFFFFFFF)
            elif op == Opcode.I32_MUL:
                b, a = stack.pop(), stack.pop()
                stack.append((a * b) & 0xFFFFFFFF)
            elif op == Opcode.I32_DIV_S:
                b, a = stack.pop(), stack.pop()
                if b == 0: raise ZeroDivisionError()
                # WASM signed div: truncates toward 0
                stack.append(int(a / b) & 0xFFFFFFFF)
            elif op == Opcode.I32_EQZ:
                stack.append(1 if stack.pop() == 0 else 0)
            elif op == Opcode.I32_EQ:
                b, a = stack.pop(), stack.pop()
                stack.append(1 if a == b else 0)
            elif op == Opcode.DROP:
                stack.pop()
            elif op == Opcode.CALL:
                idx = read_u32()
                ftype_c = self.module.types[self.module.funcs[idx - len(self.imported_funcs)].type_idx]
                c_args = [stack.pop() for _ in ftype_c.params][::-1]
                res = self._call_func(idx, c_args)
                if ftype_c.results:
                    stack.append(res)
            elif op == Opcode.RETURN:
                break
            elif op == Opcode.END:
                break
            else:
                raise NotImplementedError(f"Opcode 0x{op:02x} not implemented")

        if ftype.results:
            return stack.pop() if stack else None
        return None

# Example usage
if __name__ == "__main__":
    # Hand-assembled WASM: (func (export "add") (param i32 i32) (result i32) local.get 0 local.get 1 i32.add)
    wasm_binary = bytes([
        0x00, 0x61, 0x73, 0x6d, 0x01, 0x00, 0x00, 0x00, # header
        0x01, 0x07, 0x01, 0x60, 0x02, 0x7f, 0x7f, 0x01, 0x7f, # type: (i32,i32)->i32
        0x03, 0x02, 0x01, 0x00, # func: type 0
        0x07, 0x07, 0x01, 0x03, 0x61, 0x64, 0x64, 0x00, 0x00, # export "add" func 0
        0x0a, 0x09, 0x01, 0x07, 0x00, 0x20, 0x00, 0x20, 0x01, 0x6a, 0x0b # code
    ])

    mod = WasmModule(wasm_binary)
    inst = WasmInstance(mod)
    result = inst.call("add", 40, 2)
    print(f"add(40, 2) = {result}") # 42

    # Load from file: python3 213_wasm_runtime.py your_module.wasm
    if len(sys.argv) > 1:
        with open(sys.argv[1], 'rb') as f:
            mod = WasmModule(f.read())
            inst = WasmInstance(mod)
            print("Exports:", list(mod.exports.keys()))