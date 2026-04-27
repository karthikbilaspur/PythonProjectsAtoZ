#!/usr/bin/env python3
# 245_formal_verification.py - Formal verification with SymbiYosys
# Requires: yosys, symbiyosys, yosys-smtbmc, boolector/z3

import os
import sys
import subprocess
import argparse
import tempfile
from pathlib import Path
from textwrap import dedent

class FormalProperty:
    """Base class for SVA properties"""
    def __init__(self, name: str, desc: str = ""):
        self.name = name
        self.desc = desc

    def to_sva(self) -> str:
        raise NotImplementedError

class AssertProperty(FormalProperty):
    def __init__(self, name: str, expr: str, desc: str = ""):
        super().__init__(name, desc)
        self.expr = expr

    def to_sva(self) -> str:
        comment = f"// {self.desc}\n" if self.desc else ""
        return f"{comment}{self.name}: assert property ({self.expr});"

class AssumeProperty(FormalProperty):
    def __init__(self, name: str, expr: str, desc: str = ""):
        super().__init__(name, desc)
        self.expr = expr

    def to_sva(self) -> str:
        comment = f"// {self.desc}\n" if self.desc else ""
        return f"{comment}{self.name}: assume property ({self.expr});"

class CoverProperty(FormalProperty):
    def __init__(self, name: str, expr: str, desc: str = ""):
        super().__init__(name, desc)
        self.expr = expr

    def to_sva(self) -> str:
        comment = f"// {self.desc}\n" if self.desc else ""
        return f"{comment}{self.name}: cover property ({self.expr});"

class FormalTestbench:
    def __init__(self, dut_name: str, dut_file: str):
        self.dut_name = dut_name
        self.dut_file = dut_file
        self.properties: list[FormalProperty] = []
        self.clocks = []
        self.resets = []

    def add_clock(self, name: str, period: int = 10):
        self.clocks.append((name, period))

    def add_reset(self, name: str, active_high: bool = True):
        self.resets.append((name, active_high))

    def add_property(self, prop: FormalProperty):
        self.properties.append(prop)

    def assert_always(self, name: str, expr: str, desc: str = ""):
        self.add_property(AssertProperty(name, expr, desc))

    def assert_next(self, name: str, precond: str, postcond: str, desc: str = ""):
        expr = f"({precond}) |-> ##1 ({postcond})"
        self.add_property(AssertProperty(name, expr, desc))

    def assume_stable(self, name: str, signal: str, when: str = "1", desc: str = ""):
        expr = f"({when}) |-> $stable({signal})"
        self.add_property(AssumeProperty(name, expr, desc))

    def cover(self, name: str, expr: str, desc: str = ""):
        self.add_property(CoverProperty(name, expr, desc))

    def generate_sv_bind(self, wrapper_name: str = None) -> str:
        """Generate SystemVerilog wrapper with SVA binds"""
        wrapper_name = wrapper_name or f"{self.dut_name}_formal"
        lines = []
        lines.append(f"`include \"{self.dut_file}\"")
        lines.append("")
        lines.append(f"module {wrapper_name} #(")
        lines.append(f" // Parameters mirrored from DUT")
        lines.append(f") (")
        lines.append(f" // Auto-generated wrapper")
        lines.append(f");")
        lines.append("")
        lines.append(f" // DUT instantiation - connect ports as needed")
        lines.append(f" // For simple cases, let SymbiYosys infer from top module")
        lines.append("")
        lines.append(f" // Formal properties")
        lines.append(f" `ifdef FORMAL")
        lines.append(f" default clocking @(posedge clk); endclocking")
        lines.append(f" default disable iff (!rst_n);")
        lines.append("")

        for prop in self.properties:
            lines.append(f" {prop.to_sva()}")

        lines.append(" `endif")
        lines.append("")
        lines.append("endmodule")
        return "\n".join(lines)

    def generate_sby(self, mode="prove", depth=20, engine="smtbmc",
                     multiclock=False) -> str:
        """Generate SymbiYosys.sby config"""
        lines = []
        lines.append(f"[options]")
        lines.append(f"mode {mode}")
        lines.append(f"depth {depth}")
        lines.append(f"multiclock {'on' if multiclock else 'off'}")
        lines.append("")
        lines.append(f"[engines]")
        if engine == "smtbmc":
            lines.append(f"smtbmc boolector")
        elif engine == "abc":
            lines.append(f"abc pdr")
        else:
            lines.append(f"{engine}")
        lines.append("")
        lines.append(f"[script]")
        for f in [self.dut_file]:
            if f.endswith(".sv"):
                lines.append(f"read -sv {f}")
            else:
                lines.append(f"read -v {f}")
        lines.append(f"prep -top {self.dut_name}")
        lines.append("")
        lines.append(f"[files]")
        lines.append(f"{self.dut_file}")
        return "\n".join(lines)

    def run(self, work_dir: str = "formal_work", mode="prove",
            depth=20, engine="smtbmc", keep=False) -> int:
        """Run SymbiYosys and return exit code"""
        work_path = Path(work_dir)
        work_path.mkdir(exist_ok=True)

        sv_file = work_path / f"{self.dut_name}_formal.sv"
        sby_file = work_path / f"{self.dut_name}.sby"

        sv_file.write_text(self.generate_sv_bind())
        sby_file.write_text(self.generate_sby(mode, depth, engine))

        print(f"Running SymbiYosys: sby -f {sby_file}")
        result = subprocess.run(["sby", "-f", str(sby_file)],
                              cwd=work_path, capture_output=not keep)

        if result.returncode == 0:
            print(f"PASS: All properties proven")
        else:
            print(f"FAIL: See {work_path}/{self.dut_name}/ for traces")
            if mode == "bmc":
                vcd = work_path / self.dut_name / "engine_0" / "trace.vcd"
                if vcd.exists():
                    print(f"Counterexample: gtkwave {vcd}")

        return result.returncode

# Example: Verify a FIFO
def prove_fifo():
    # Create simple FIFO Verilog if it doesn't exist
    fifo_v = Path("fifo.v")
    if not fifo_v.exists():
        fifo_v.write_text(dedent("""
        module fifo #(parameter DEPTH=8, WIDTH=8) (
            input wire clk,
            input wire rst_n,
            input wire wr_en,
            input wire rd_en,
            input wire [WIDTH-1:0] din,
            output reg [WIDTH-1:0] dout,
            output wire full,
            output wire empty
        );
            reg [WIDTH-1:0] mem [0:DEPTH-1];
            reg [$clog2(DEPTH):0] wptr, rptr;

            assign empty = (wptr == rptr);
            assign full = (wptr[$clog2(DEPTH)]!= rptr[$clog2(DEPTH)]) &&
                          (wptr[$clog2(DEPTH)-1:0] == rptr[$clog2(DEPTH)-1:0]);

            always @(posedge clk) begin
                if (!rst_n) begin
                    wptr <= 0; rptr <= 0;
                end else begin
                    if (wr_en &&!full) begin
                        mem[wptr[$clog2(DEPTH)-1:0]] <= din;
                        wptr <= wptr + 1;
                    end
                    if (rd_en &&!empty) begin
                        dout <= mem[rptr[$clog2(DEPTH)-1:0]];
                        rptr <= rptr + 1;
                    end
                end
            end
        endmodule
        """))

    tb = FormalTestbench("fifo", "fifo.v")
    tb.add_clock("clk")
    tb.add_reset("rst_n", active_high=False)

    # Assumptions - constrain inputs
    tb.add_property(AssumeProperty("a_no_wr_when_full",
        "full |->!wr_en", "Don't write when full"))
    tb.add_property(AssumeProperty("a_no_rd_when_empty",
        "empty |->!rd_en", "Don't read when empty"))

    # Assertions - properties to prove
    tb.assert_always("a_full_empty_exclusive",
        "!(full && empty)", "FIFO can't be full and empty")

    tb.assert_next("a_wptr_incr",
        "wr_en &&!full", "wptr == $past(wptr) + 1",
        "Write pointer increments on write")

    tb.assert_next("a_rptr_incr",
        "rd_en &&!empty", "rptr == $past(rptr) + 1",
        "Read pointer increments on read")

    # Data integrity: use formal-specific memory
    tb.add_property(AssertProperty("a_data_check",
        "(rd_en &&!empty) |-> ##1 (dout == $past(mem[$past(rptr)]))",
        "Data out matches what was written"))

    # Cover: can we actually go full?
    tb.cover("c_reach_full", "full", "Check FIFO can become full")
    tb.cover("c_write_read", "wr_en && rd_en", "Simultaneous read/write")

    return tb.run(mode="prove", depth=20, engine="smtbmc")

# Example: Verify counter from earlier
def prove_counter():
    counter_v = Path("counter.v")
    if not counter_v.exists():
        counter_v.write_text(dedent("""
        module counter #(parameter WIDTH=8)(
            input wire clk, rst_n, enable,
            output reg [WIDTH-1:0] count
        );
            always @(posedge clk or negedge rst_n) begin
                if (!rst_n) count <= 0;
                else if (enable) count <= count + 1;
            end
        endmodule
        """))

    tb = FormalTestbench("counter", "counter.v")
    tb.add_clock("clk")
    tb.add_reset("rst_n", active_high=False)

    tb.assert_always("a_count_bound",
        "count < 2**WIDTH", "Counter stays in range")

    tb.assert_next("a_count_incr",
        "rst_n && enable", "count == $past(count) + 1",
        "Counter increments when enabled")

    tb.assert_next("a_count_hold",
        "rst_n &&!enable", "$stable(count)",
        "Counter holds when disabled")

    tb.cover("c_reach_max", "count == {WIDTH{1'b1}}", "Counter reaches max")

    return tb.run(mode="prove", depth=16)

def main():
    parser = argparse.ArgumentParser(description="Formal verification with SymbiYosys")
    parser.add_argument("target", choices=["fifo", "counter"], help="What to verify")
    parser.add_argument("--mode", default="prove", choices=["prove", "bmc", "cover"])
    parser.add_argument("--depth", type=int, default=20, help="BMC depth")
    parser.add_argument("--engine", default="smtbmc", choices=["smtbmc", "abc"])
    parser.add_argument("--keep", action="store_true", help="Keep work dir")
    args = parser.parse_args()

    if args.target == "fifo":
        ret = prove_fifo()
    else:
        ret = prove_counter()

    sys.exit(ret)

if __name__ == "__main__":
    main()