#!/usr/bin/env python3
import subprocess
import tempfile
import os
import sys
import signal
import time
from pathlib import Path

# Minimal sched_ext FIFO scheduler in eBPF C
# Based on Linux samples/sched_ext/scx_simple.bpf.c
EBPF_SCHED_SOURCE = r"""
/* SPDX-License-Identifier: GPL-2.0 */
#include "vmlinux.h"
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_tracing.h>
#include "scx_common.bpf.h"

char _license[] SEC("license") = "GPL";

/*
 * Simple FIFO scheduler: all tasks go into one global DSQ.
 * Good for demonstrating sched_ext, terrible for performance.
 */
#define SHARED_DSQ_ID 0

struct {
    __uint(type, BPF_MAP_TYPE_PERCPU_ARRAY);
    __uint(max_entries, 1);
    __type(key, u32);
    __type(value, u64);
} stats SEC(".maps");

static void stat_inc(u32 idx)
{
    u64 *cnt = bpf_map_lookup_elem(&stats, &idx);
    if (cnt)
        (*cnt)++;
}

SEC("syscall")
int BPF_PROG(simple_init)
{
    scx_bpf_create_dsq(SHARED_DSQ_ID, -1);
    bpf_printk("sched_ext: simple FIFO scheduler loaded");
    return 0;
}

SEC("syscall")
int BPF_PROG(simple_exit, struct scx_exit_info *ei)
{
    bpf_printk("sched_ext: simple scheduler exiting, reason %d", ei->reason);
    return 0;
}

/*
 * select_cpu: Pick a CPU for a waking task. We just use default.
 */
SEC("kfunc")
s32 BPF_PROG(simple_select_cpu, struct task_struct *p, s32 prev_cpu, u64 wake_flags)
{
    return scx_bpf_select_cpu_dfl(p, prev_cpu, wake_flags, NULL);
}

/*
 * enqueue: Task is ready to run. Put it in our shared DSQ.
 */
SEC("kfunc")
void BPF_PROG(simple_enqueue, struct task_struct *p, u64 enq_flags)
{
    stat_inc(0); // count enqueues
    scx_bpf_dsq_insert(p, SHARED_DSQ_ID, SCX_SLICE_DFL, enq_flags);
}

/*
 * dispatch: Move tasks from DSQ to CPUs. Pull from shared DSQ to local.
 */
SEC("kfunc")
void BPF_PROG(simple_dispatch, s32 cpu, struct task_struct *prev)
{
    scx_bpf_dsq_move_to_local(SHARED_DSQ_ID);
}

/*
 * running: Task is now running on CPU.
 */
SEC("kfunc")
void BPF_PROG(simple_running, struct task_struct *p)
{
}

/*
 * stopping: Task is leaving CPU.
 */
SEC("kfunc")
void BPF_PROG(simple_stopping, struct task_struct *p, bool runnable)
{
}

/*
 * Set all the ops to our functions
 */
SEC(".struct_ops.link")
struct sched_ext_ops simple_ops = {
    .select_cpu     = (void *)simple_select_cpu,
    .enqueue        = (void *)simple_enqueue,
    .dispatch       = (void *)simple_dispatch,
    .running        = (void *)simple_running,
    .stopping       = (void *)simple_stopping,
    .init           = (void *)simple_init,
    .exit           = (void *)simple_exit,
    .name           = "simple_fifo",
};
"""

SCX_COMMON_HEADER = r"""
/* SPDX-License-Identifier: GPL-2.0 */
/* Minimal subset of scx_common.bpf.h for compilation */
#ifndef __SCX_COMMON_BPF_H
#define __SCX_COMMON_BPF_H

#define SCX_SLICE_DFL 20000000ULL // 20ms default slice

enum scx_dsq_id_flags {
    SCX_DSQ_LOCAL = 0,
    SCX_DSQ_GLOBAL = 1,
};

extern void scx_bpf_create_dsq(u64 dsq_id, s32 node) __ksym;
extern void scx_bpf_dsq_insert(struct task_struct *p, u64 dsq_id, u64 slice, u64 enq_flags) __ksym;
extern bool scx_bpf_dsq_move_to_local(u64 dsq_id) __ksym;
extern s32 scx_bpf_select_cpu_dfl(struct task_struct *p, s32 prev_cpu, u64 wake_flags, const struct cpumask *cpus_allowed) __ksym;

#endif
"""

class SchedExtLoader:
    def __init__(self):
        self.bpf_obj_path = None
        self.prog_link = None
        self.running = False

    def check_kernel_support(self):
        """Check if sched_ext is available"""
        if not Path("/sys/kernel/sched_ext").exists():
            raise RuntimeError("sched_ext not available. Need Linux 6.12+ with CONFIG_SCHED_EXT=y")
        state = Path("/sys/kernel/sched_ext/state").read_text().strip()
        print(f"Current scheduler state: {state}")

    def compile_bpf(self):
        """Compile eBPF C to object using clang"""
        tmpdir = Path(tempfile.mkdtemp(prefix="sched_ext_"))
        print(f"Compiling in {tmpdir}")

        # Write source files
        (tmpdir / "simple_sched.bpf.c").write_text(EBPF_SCHED_SOURCE)
        (tmpdir / "scx_common.bpf.h").write_text(SCX_COMMON_HEADER)

        # Generate vmlinux.h if missing
        vmlinux_h = tmpdir / "vmlinux.h"
        if not vmlinux_h.exists():
            print("Generating vmlinux.h...")
            subprocess.run([
                "bpftool", "btf", "dump", "file", "/sys/kernel/btf/vmlinux", "format", "c"
            ], stdout=vmlinux_h.open("w"), check=True)

        # Compile with clang
        obj_path = tmpdir / "simple_sched.bpf.o"
        cmd = [
            "clang", "-O2", "-g", "-target", "bpf",
            "-D__TARGET_ARCH_x86", # change if not x86_64
            "-I", str(tmpdir),
            "-c", str(tmpdir / "simple_sched.bpf.c"),
            "-o", str(obj_path)
        ]
        print("Running:", " ".join(cmd))
        subprocess.run(cmd, check=True)
        self.bpf_obj_path = obj_path
        return obj_path

    def load_scheduler(self):
        """Load and attach the sched_ext scheduler"""
        if not self.bpf_obj_path:
            self.compile_bpf()

        print(f"Loading {self.bpf_obj_path}...")
        # bpftool struct_ops register loads and attaches sched_ext
        cmd = ["bpftool", "struct_ops", "register", str(self.bpf_obj_path)]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode!= 0:
            print("bpftool stderr:", proc.stderr)
            raise RuntimeError("Failed to load scheduler")
        print(proc.stdout)
        print("Scheduler loaded. Check /sys/kernel/sched_ext/state")

    def unload_scheduler(self):
        """Detach sched_ext and restore default CFS"""
        print("Unloading sched_ext scheduler...")
        try:
            subprocess.run(["bpftool", "struct_ops", "unregister", "bpf_simple_sched"], check=True)
        except subprocess.CalledProcessError:
            # Fallback: write to sysfs
            Path("/sys/kernel/sched_ext/state").write_text("none")
        print("Restored default scheduler")

    def show_stats(self):
        """Read stats from BPF map"""
        try:
            out = subprocess.run(
                ["bpftool", "map", "dump", "name", "stats"],
                capture_output=True, text=True, check=True
            )
            print("Enqueue count from BPF map:")
            print(out.stdout)
        except Exception as e:
            print(f"Could not read stats: {e}")

    def run(self):
        self.check_kernel_support()
        self.load_scheduler()
        self.running = True

        def handle_sigint(sig, frame):
            print("\nCaught SIGINT, unloading...")
            self.running = False

        signal.signal(signal.SIGINT, handle_sigint)
        signal.signal(signal.SIGTERM, handle_sigint)

        print("Scheduler active. Press Ctrl+C to unload and restore CFS.")
        try:
            while self.running:
                time.sleep(2)
                self.show_stats()
        finally:
            self.unload_scheduler()

def main():
    if os.geteuid()!= 0:
        print("Must run as root to change scheduler")
        sys.exit(1)

    loader = SchedExtLoader()
    loader.run()

if __name__ == "__main__":
    main()