"""
Use dis module to read/modify Python bytecode
Run: python 175_compiler_bytecode.py
"""
import dis
import types
import sys

# ========== 1. BYTECODE पढ़ना ==========
def example_func(x, y):
    z = x + y
    if z > 10:
        return z * 2
    return z

print("=" * 60)
print("1. DISASSEMBLY OF example_func:")
print("=" * 60)
dis.dis(example_func)

"""
Output समझो:
Line Num Instruction Arg Argval मतलब

15 0 LOAD_FAST 0 x x को stack पर लाओ
       2 LOAD_FAST 1 y y को stack पर लाओ
       4 BINARY_ADD stack: x+y
       6 STORE_FAST 2 z z = result
16 8 LOAD_FAST 2 z z को stack पर लाओ
      10 LOAD_CONST 1 10 10 को stack पर लाओ
      12 COMPARE_OP 4 > z > 10?
      14 POP_JUMP_IF_FALSE 22 अगर False तो line 22 पर jump
...
"""

# ========== 2. CODE OBJECT की जानकारी निकालना ==========
print("\n" + "=" * 60)
print("2. CODE OBJECT DETAILS:")
print("=" * 60)
code_obj = example_func.__code__
print(f"Function name: {code_obj.co_name}")
print(f"Arguments: {code_obj.co_varnames[:code_obj.co_argcount]}")
print(f"Local vars: {code_obj.co_varnames}")
print(f"Constants: {code_obj.co_consts}") # None, 10, 2
print(f"Bytecode length: {len(code_obj.co_code)} bytes")
print(f"Raw bytecode: {code_obj.co_code}") # bytes object

# ========== 3. BYTECODE MODIFY करना ==========
print("\n" + "=" * 60)
print("3. MODIFYING BYTECODE - बदलो + को * में:")
print("=" * 60)

def original_add(a, b):
    return a + b

print("Original function:")
dis.dis(original_add)
print(f"Original result: 5 + 3 = {original_add(5, 3)}")

# अब bytecode modify करते हैं
code = original_add.__code__
co_code = bytearray(code.co_code) # mutable copy बनाओ

# Python 3.11+ में BINARY_ADD का opcode 0
# Python 3.10- में BINARY_ADD का opcode 23
# हम BINARY_MULTIPLY use करेंगे: 3.11+ = 20, 3.10- = 20 same
BINARY_ADD_OLD = 23 # Python 3.10
BINARY_ADD_NEW = 0 # Python 3.11+
BINARY_MULTIPLY = 20 # दोनों में same

# bytecode में BINARY_ADD ढूंढकर BINARY_MULTIPLY से replace करो
for i, byte in enumerate(co_code):
    if byte == BINARY_ADD_OLD or byte == BINARY_ADD_NEW:
        co_code[i] = BINARY_MULTIPLY
        print(f"Replaced opcode at position {i}")
        break

# नया code object बनाओ - सारे पुराने attributes copy करके बस co_code बदलो
modified_code = types.CodeType(
    code.co_argcount,
    code.co_posonlyargcount,
    code.co_kwonlyargcount,
    code.co_nlocals,
    code.co_stacksize,
    code.co_flags,
    bytes(co_code), # यही हमारा modified bytecode है
    code.co_consts,
    code.co_names,
    code.co_varnames,
    code.co_filename,
    code.co_name,
    code.co_qualname,
    code.co_firstlineno,
    code.co_linetable, # Python 3.11+
    code.co_exceptiontable, # Python 3.11+
    code.co_freevars,
    code.co_cellvars,
)

# Python 3.10 के लिए अलग signature है
if sys.version_info < (3, 11):
    modified_code = types.CodeType(
        code.co_argcount,
        code.co_posonlyargcount,
        code.co_kwonlyargcount,
        code.co_nlocals,
        code.co_stacksize,
        code.co_flags,
        bytes(co_code),
        code.co_consts,
        code.co_names,
        code.co_varnames,
        code.co_filename,
        code.co_name,
        code.co_firstlineno,
        code.co_lnotab,
        code.co_freevars,
        code.co_cellvars,
    )

# नया function बनाओ modified code से
modified_add = types.FunctionType(modified_code, globals(), "modified_add")

print("\nModified function:")
dis.dis(modified_add)
print(f"Modified result: 5 * 3 = {modified_add(5, 3)}") # अब multiply करेगा!

# ========== 4. BYTECODE INSTRUCTION LIST देखना ==========
print("\n" + "=" * 60)
print("4. INSTRUCTION OBJECTS:")
print("=" * 60)
instructions = list(dis.get_instructions(example_func))
for instr in instructions[:5]: # पहले 5 instruction
    print(f"{instr.offset:>3} {instr.opname:<20} {instr.arg:<3} {instr.argval}")