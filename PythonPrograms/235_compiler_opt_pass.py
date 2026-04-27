#!/usr/bin/env python3
import sys
from llvmlite import ir
from llvmlite import binding as llvm

# Initialize LLVM
llvm.initialize()
llvm.initialize_native_target()
llvm.initialize_native_asmprinter()

def is_const_int(val):
    """Check if LLVM value is a constant integer"""
    return isinstance(val, llvm.ValueRef) and val.is_constant and val.type.kind == llvm.TypeKind.integer

def get_const_int(val):
    """Extract Python int from LLVM constant"""
    return int(val.get_constant_value())

class SimpleConstantFoldPass:
    """Walk functions and fold constant integer binops: add, sub, mul"""

    def __init__(self, module_ref):
        self.module = module_ref
        self.changes = 0

    def run(self):
        for func in self.module.functions:
            if func.is_declaration:
                continue
            self._run_on_function(func)
        return self.changes

    def _run_on_function(self, func):
        # Collect instructions to replace to avoid modifying while iterating
        replacements = []

        for block in func.blocks:
            for inst in block.instructions:
                if not inst.opcode in {'add', 'sub', 'mul'}:
                    continue
                if inst.type.kind!= llvm.TypeKind.integer:
                    continue

                ops = list(inst.operands)
                if len(ops)!= 2:
                    continue

                if is_const_int(ops[0]) and is_const_int(ops[1]):
                    lhs = get_const_int(ops[0])
                    rhs = get_const_int(ops[1])

                    if inst.opcode == 'add':
                        result = lhs + rhs
                    elif inst.opcode == 'sub':
                        result = lhs - rhs
                    elif inst.opcode == 'mul':
                        result = lhs * rhs
                    else:
                        continue

                    const_val = llvm.Constant.int(inst.type, result)
                    replacements.append((inst, const_val))

        # Do the replacements
        for old_inst, new_val in replacements:
            old_inst.replace_all_uses_with(new_val)
            old_inst.erase_from_parent()
            self.changes += 1
            print(f"Folded {old_inst} -> {new_val}")

def run_pass_on_file(input_path, output_path=None):
    # Load IR from.ll or.bc file
    with open(input_path, 'rb') as f:
        data = f.read()

    if input_path.endswith('.bc'):
        module_ref = llvm.parse_bitcode(data)
    else:
        module_ref = llvm.parse_assembly(data.decode('utf-8'))

    module_ref.name = input_path
    print(f"Loaded module: {module_ref.name}")
    print(f"Functions: {[f.name for f in module_ref.functions if not f.is_declaration]}")

    # Run our pass
    opt_pass = SimpleConstantFoldPass(module_ref)
    changes = opt_pass.run()
    print(f"\nPass complete. Total instructions folded: {changes}")

    # Write output
    if output_path:
        out_data = str(module_ref)
        with open(output_path, 'w') as f:
            f.write(out_data)
        print(f"Wrote optimized IR to {output_path}")
    else:
        print("\n=== Optimized IR ===")
        print(module_ref)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <input.ll/.bc> [output.ll]")
        print("Example: python 235_compiler_opt_pass.py input.ll output.ll")
        sys.exit(1)

    in_file = sys.argv[1]
    out_file = sys.argv[2] if len(sys.argv) > 2 else None
    run_pass_on_file(in_file, out_file)