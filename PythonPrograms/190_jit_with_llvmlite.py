"""
190_jit_with_llvmlite.py - JIT Compile Hot Loops using llvmlite

Takes a Python loop, compiles it to LLVM IR, then JITs to native code.
Compares speed: pure Python vs llvmlite JIT.
Run: pip install llvmlite
     python 190_jit_with_llvmlite.py
"""
import time
import llvmlite.ir as ir
import llvmlite.binding as llvm

# --- Initialize LLVM ---
llvm.initialize()
llvm.initialize_native_target()
llvm.initialize_native_asmprinter()

# --- Pure Python version: baseline ---
def py_sum_squares(n: int) -> int:
    """Sum of squares 0..n-1. Hot loop to JIT."""
    total = 0
    i = 0
    while i < n:
        total += i * i
        i += 1
    return total

# --- Build LLVM IR for sum_squares ---
def build_llvm_sum_squares():
    """
    LLVM IR equivalent of py_sum_squares.
    Function signature: i64 @sum_squares(i64 n)
    """
    # 1. Create module + function type
    mod = ir.Module(name="jit_module")
    fnty = ir.FunctionType(ir.IntType(64), [ir.IntType(64)]) # i64 (i64)
    func = ir.Function(mod, fnty, name="sum_squares")

    # 2. Create basic blocks: entry, loop, exit
    entry = func.append_basic_block("entry")
    loop = func.append_basic_block("loop")
    exit_b = func.append_basic_block("exit")

    # 3. Entry: allocate locals, init to 0
    builder = ir.IRBuilder(entry)
    n = func.args[0]; n.name = "n"
    total_ptr = builder.alloca(ir.IntType(64), name="total")
    i_ptr = builder.alloca(ir.IntType(64), name="i")
    builder.store(ir.Constant(ir.IntType(64), 0), total_ptr)
    builder.store(ir.Constant(ir.IntType(64), 0), i_ptr)
    builder.branch(loop)

    # 4. Loop: while (i < n) { total += i*i; i++ }
    builder = ir.IRBuilder(loop)
    i = builder.load(i_ptr, "i")
    total = builder.load(total_ptr, "total")
    # condition: i < n
    cond = builder.icmp_signed('<', i, n, "cond")
    with builder.if_else(cond) as (then, otherwise):
        with then:
            # total += i * i
            i_sq = builder.mul(i, i, "i_sq")
            new_total = builder.add(total, i_sq, "new_total")
            builder.store(new_total, total_ptr)
            # i++
            new_i = builder.add(i, ir.Constant(ir.IntType(64), 1), "new_i")
            builder.store(new_i, i_ptr)
            builder.branch(loop)
        with otherwise:
            builder.branch(exit_b)

    # 5. Exit: return total
    builder = ir.IRBuilder(exit_b)
    ret_total = builder.load(total_ptr, "ret_total")
    builder.ret(ret_total)
    return mod, func

# --- JIT compile module and return callable ---
def jit_compile(module: ir.Module, func_name: str):
    """Compile LLVM IR to native code. Return ctypes function ptr."""
    # Parse IR and verify
    llvm_mod = llvm.parse_assembly(str(module))
    llvm_mod.verify()

    # Create JIT execution engine
    target = llvm.Target.from_default_triple()
    target_machine = target.create_target_machine()
    engine = llvm.create_mcjit_compiler(llvm_mod, target_machine)

    # Finalize object and get function pointer
    engine.finalize_object()
    engine.run_static_constructors()
    func_ptr = engine.get_function_address(func_name)

    # Wrap as ctypes callable: i64 (i64)
    import ctypes
    cfunc = ctypes.CFUNCTYPE(ctypes.c_int64, ctypes.c_int64)(func_ptr)
    return cfunc, engine # keep engine alive

# --- Benchmark Python vs JIT ---
def benchmark():
    N = 10_000_000

    # 1. Pure Python
    t0 = time.time()
    res_py = py_sum_squares(N)
    t_py = time.time() - t0

    # 2. JIT compile once
    mod, _ = build_llvm_sum_squares()
    jit_func, _engine = jit_compile(mod, "sum_squares")

    # 3. JIT run, measure after warmup
    _ = jit_func(100) # warmup
    t0 = time.time()
    res_jit = jit_func(N)
    t_jit = time.time() - t0

    print(f"N = {N:,}")
    print(f"Python: {res_py:,} time: {t_py:.4f}s")
    print(f"JIT: {res_jit:,} time: {t_jit:.4f}s")
    print(f"Speedup: {t_py / t_jit:.1f}x")

    # Dump IR for inspection
    print("\n--- LLVM IR ---")
    print(mod)

if __name__ == "__main__":
    benchmark()