#!/usr/bin/env python3
"""
Website Blocker
Blocks sites by editing hosts file during work hours, unblocks after.
Run as Admin/root: sudo python website_blocker.py
"""

import os
import sys
import time
import platform
from datetime import datetime, time as dt_time

# === CONFIGURE THIS ===
BLOCKED_SITES = [
    "www.youtube.com",
    "youtube.com",
    "www.reddit.com",
    "reddit.com",
    "www.twitter.com",
    "twitter.com",
    "www.instagram.com",
    "instagram.com"
]

WORK_START = dt_time(9, 0) # 9:00 AM
WORK_END = dt_time(17, 0) # 5:00 PM

# Set to [] to block 24/7 until you manually unblock
WORK_DAYS = [0, 1, 2, 3, 4] # Mon=0, Sun=6. Empty list = every day
# === END CONFIG ===

REDIRECT_IP = "127.0.0.1"
MARKER_START = "# >>> WEBSITE BLOCKER START"
MARKER_END = "# <<< WEBSITE BLOCKER END"

def get_hosts_path():
    system = platform.system()
    if system == "Windows":
        return r"C:\Windows\System32\drivers\etc\hosts"
    else: # Linux, macOS
        return "/etc/hosts"

def is_admin():
    try:
        if platform.system() == "Windows":
            import ctypes
            return ctypes.windll.shell32.IsUserAnAdmin()
        else:
            return os.geteuid() == 0
    except:
        return False

def read_hosts():
    path = get_hosts_path()
    try:
        with open(path, "r") as f:
            return f.readlines()
    except PermissionError:
        print("ERROR: Permission denied. Run as Administrator/sudo.")
        sys.exit(1)
    except FileNotFoundError:
        print(f"ERROR: Hosts file not found at {path}")
        sys.exit(1)

def write_hosts(lines):
    path = get_hosts_path()
    try:
        with open(path, "w") as f:
            f.writelines(lines)
        # Flush DNS cache
        if platform.system() == "Windows":
            os.system("ipconfig /flushdns > nul")
        elif platform.system() == "Darwin":
            os.system("dscacheutil -flushcache; sudo killall -HUP mDNSResponder")
        else:
            os.system("sudo systemctl restart nscd 2>/dev/null || true")
    except PermissionError:
        print("ERROR: Permission denied. Run as Administrator/sudo.")
        sys.exit(1)

def block_sites():
    lines = read_hosts()

    # Remove old block if exists
    new_lines = []
    in_block = False
    for line in lines:
        if MARKER_START in line:
            in_block = True
            continue
        if MARKER_END in line:
            in_block = False
            continue
        if not in_block:
            new_lines.append(line)

    # Add new block
    new_lines.append(f"\n{MARKER_START}\n")
    for site in BLOCKED_SITES:
        new_lines.append(f"{REDIRECT_IP} {site}\n")
        if not site.startswith("www."):
            new_lines.append(f"{REDIRECT_IP} www.{site}\n")
    new_lines.append(f"{MARKER_END}\n")

    write_hosts(new_lines)
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Blocked {len(BLOCKED_SITES)} sites")

def unblock_sites():
    lines = read_hosts()
    new_lines = []
    in_block = False
    removed = False

    for line in lines:
        if MARKER_START in line:
            in_block = True
            removed = True
            continue
        if MARKER_END in line:
            in_block = False
            continue
        if not in_block:
            new_lines.append(line)

    if removed:
        # Remove trailing empty lines we might have added
        while new_lines and new_lines[-1].strip() == "":
            new_lines.pop()
        if new_lines:
            new_lines[-1] = new_lines[-1].rstrip() + "\n"

        write_hosts(new_lines)
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Unblocked sites")
        return True
    return False

def is_work_time():
    now = datetime.now()
    if WORK_DAYS and now.weekday() not in WORK_DAYS:
        return False
    return WORK_START <= now.time() <= WORK_END

def main():
    if not is_admin():
        print("ERROR: This script must run as Administrator/root to edit hosts file.")
        if platform.system() == "Windows":
            print("Right-click Command Prompt -> 'Run as administrator'")
        else:
            print("Run with: sudo python website_blocker.py")
        sys.exit(1)

    if len(sys.argv) > 1:
        if sys.argv[1] == "block":
            block_sites()
            return
        elif sys.argv[1] == "unblock":
            unblock_sites()
            return
        elif sys.argv[1] == "status":
            lines = read_hosts()
            blocked = any(MARKER_START in line for line in lines)
            print(f"Status: {'BLOCKED' if blocked else 'UNBLOCKED'}")
            print(f"Work hours: {WORK_START} - {WORK_END}")
            print(f"Work days: {WORK_DAYS if WORK_DAYS else 'Every day'}")
            return

    print(f"Website Blocker running. Work hours: {WORK_START} - {WORK_END}")
    print("Press Ctrl+C to stop and unblock.\n")

    try:
        while True:
            if is_work_time():
                block_sites()
            else:
                unblock_sites()

            # Check every 60 seconds
            time.sleep(60)
    except KeyboardInterrupt:
        print("\nStopping... unblocking sites.")
        unblock_sites()

if __name__ == "__main__":
    main()