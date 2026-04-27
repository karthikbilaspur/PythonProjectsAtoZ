#!/usr/bin/env python3
"""
Screenshot Taker
Automatically takes screenshots every X minutes using pyautogui.
Usage: python screenshot_taker.py [interval_minutes]
"""

import pyautogui
import time
import os
import sys
import argparse
from datetime import datetime

# === DEFAULT CONFIG ===
INTERVAL_MINUTES = 5 # Default if no arg given
SAVE_FOLDER = "screenshots"
FILENAME_PREFIX = "screen"
IMAGE_FORMAT = "png" # png or jpg
COMPRESS_JPG_QUALITY = 85 # Only used if IMAGE_FORMAT = "jpg"
# === END CONFIG ===

def setup_folder():
    """Create save folder if it doesn't exist"""
    if not os.path.exists(SAVE_FOLDER):
        os.makedirs(SAVE_FOLDER)
        print(f"Created folder: {SAVE_FOLDER}")

def take_screenshot():
    """Take screenshot and save with timestamp"""
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"{FILENAME_PREFIX}_{timestamp}.{IMAGE_FORMAT}"
    filepath = os.path.join(SAVE_FOLDER, filename)

    try:
        if IMAGE_FORMAT.lower() == "jpg":
            # JPG needs quality param
            screenshot = pyautogui.screenshot()
            screenshot.save(filepath, quality=COMPRESS_JPG_QUALITY, optimize=True)
        else:
            # PNG default
            pyautogui.screenshot(filepath)

        # Get file size
        size_kb = os.path.getsize(filepath) / 1024
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Saved {filename} ({size_kb:.1f} KB)")
        return filepath
    except Exception as e:
        print(f"ERROR taking screenshot: {e}")
        return None

def cleanup_old(folder, keep_last_n=None, older_than_days=None):
    """Optional: delete old screenshots to save space"""
    if not keep_last_n and not older_than_days:
        return

    files = [os.path.join(folder, f) for f in os.listdir(folder) if f.startswith(FILENAME_PREFIX)]
    files.sort(key=os.path.getmtime)

    deleted = 0
    if keep_last_n and len(files) > keep_last_n:
        for f in files[:-keep_last_n]:
            os.remove(f)
            deleted += 1

    if older_than_days:
        cutoff = time.time() - older_than_days * 86400
        for f in files:
            if os.path.getmtime(f) < cutoff:
                os.remove(f)
                deleted += 1

    if deleted:
        print(f"Cleanup: deleted {deleted} old screenshots")

def main():
    parser = argparse.ArgumentParser(description="Auto screenshot taker")
    parser.add_argument("interval", nargs="?", type=float, default=INTERVAL_MINUTES,
                        help="Interval in minutes between screenshots")
    parser.add_argument("--once", action="store_true", help="Take one screenshot and exit")
    parser.add_argument("--folder", type=str, default=SAVE_FOLDER, help="Save folder path")
    parser.add_argument("--keep", type=int, help="Keep only last N screenshots")
    parser.add_argument("--days", type=int, help="Delete screenshots older than N days")
    args = parser.parse_args()

    global SAVE_FOLDER
    SAVE_FOLDER = args.folder
    setup_folder()

    if args.once:
        take_screenshot()
        return

    interval_sec = args.interval * 60
    print(f"=== Screenshot Taker Running ===")
    print(f"Interval: {args.interval} min ({interval_sec} sec)")
    print(f"Saving to: {os.path.abspath(SAVE_FOLDER)}")
    print(f"Format: {IMAGE_FORMAT.upper()}")
    print("Press Ctrl+C to stop\n")

    count = 0
    try:
        while True:
            take_screenshot()
            count += 1

            # Cleanup every 10 shots if enabled
            if (args.keep or args.days) and count % 10 == 0:
                cleanup_old(SAVE_FOLDER, args.keep, args.days)

            time.sleep(interval_sec)
    except KeyboardInterrupt:
        print(f"\nStopped. Took {count} screenshots total.")
        if args.keep or args.days:
            cleanup_old(SAVE_FOLDER, args.keep, args.days)

if __name__ == "__main__":
    # Prevent pyautogui fail-safe from triggering if mouse hits corner
    pyautogui.FAILSAFE = True
    main()