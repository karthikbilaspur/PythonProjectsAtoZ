"""
187_ebpf_monitor.py - eBPF Syscall Monitor using BCC

Traces execve and openat syscalls system-wide. Prints comm, pid, filename.
Uses BPF_PERF_OUTPUT to stream events from kernel to Python.
Run: sudo python 187_ebpf_monitor.py
Requires: pip install bcc, kernel headers, clang/llvm
Test: sudo python 187_ebpf_monitor.py # in one terminal
      ls /etc/passwd # in another terminal to trigger events
"""
from bcc import BPF
from bcc.utils import printb
import ctypes as ct
import signal
import time

# --- BPF C program: runs in kernel ---
bpf_program = """
#include <uapi/linux/ptrace.h>
#include <linux/sched.h>
#include <linux/fs.h>

// Event structure sent to userspace via perf buffer
struct data_t {
    u32 pid; // process ID
    u32 uid; // user ID
    char comm[16]; // process name
    char syscall[8]; // "execve" or "openat"
    char fname[256]; // filename arg
};

BPF_PERF_OUTPUT(events); // creates perf buffer for events

// kprobe for sys_execve entry: int execve(const char *filename,...)
int trace_execve(struct pt_regs *ctx, const char __user *filename) {
    struct data_t data = {};
    u64 pid_tgid = bpf_get_current_pid_tgid();
    data.pid = pid_tgid >> 32;
    data.uid = bpf_get_current_uid_gid();
    bpf_get_current_comm(&data.comm, sizeof(data.comm));
    __builtin_memcpy(data.syscall, "execve", 7);
    // Safely read userspace string into kernel buffer
    bpf_probe_read_user_str(&data.fname, sizeof(data.fname), (void *)filename);
    events.perf_submit(ctx, &data, sizeof(data));
    return 0;
}

// kprobe for sys_openat: int openat(int dfd, const char *filename,...)
int trace_openat(struct pt_regs *ctx, int dfd, const char __user *filename) {
    struct data_t data = {};
    u64 pid_tgid = bpf_get_current_pid_tgid();
    data.pid = pid_tgid >> 32;
    data.uid = bpf_get_current_uid_gid();
    bpf_get_current_comm(&data.comm, sizeof(data.comm));
    __builtin_memcpy(data.syscall, "openat", 7);
    bpf_probe_read_user_str(&data.fname, sizeof(data.fname), (void *)filename);

    // Filter: ignore noisy paths to reduce spam
    if (data.fname[0] == '/') {
        // Only submit if absolute path
        events.perf_submit(ctx, &data, sizeof(data));
    }
    return 0;
}
"""

# --- Python: load BPF, attach kprobes, poll events ---
class Data(ct.Structure):
    """Must match struct data_t in BPF C code"""
    _fields_ = [
        ("pid", ct.c_uint),
        ("uid", ct.c_uint),
        ("comm", ct.c_char * 16),
        ("syscall", ct.c_char * 8),
        ("fname", ct.c_char * 256),
    ]

def print_event(cpu, data, size):
    """Callback: called for each event from kernel"""
    event = ct.cast(data, ct.POINTER(Data)).contents
    ts = time.strftime("%H:%M:%S")
    # Use printb to handle bytes from kernel
    printb(b"%-8s %-7s %-6d %-6d %-16s %s" % (
        ts.encode(), event.syscall, event.pid, event.uid, event.comm, event.fname
    ))

def main():
    print("Tracing execve & openat... Ctrl-C to end")
    print("%-8s %-7s %-6s %-6s %-16s %s" % ("TIME", "SYSCALL", "PID", "UID", "COMM", "FILE"))

    # 1. Load BPF program
    b = BPF(text=bpf_program)

    # 2. Attach kprobes to syscall entry points
    # Note: function names are __x64_sys_execve on modern kernels
    b.attach_kprobe(event=b.get_syscall_fnname("execve"), fn_name="trace_execve")
    b.attach_kprobe(event=b.get_syscall_fnname("openat"), fn_name="trace_openat")

    # 3. Open perf buffer and set callback
    b["events"].open_perf_buffer(print_event)

    # 4. Poll for events until Ctrl-C
    while True:
        try:
            b.perf_buffer_poll(timeout=100) # ms
        except KeyboardInterrupt:
            print("\nDetaching...")
            exit()

if __name__ == "__main__":
    main()