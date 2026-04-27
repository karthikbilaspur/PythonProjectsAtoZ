#!/usr/bin/env python3
"""
Alarm Clock using time.sleep
Sets a timer and plays a sound when time is up.
Usage: python alarm_clock.py
"""

import time
import sys
import os
import platform

def seconds_to_hms(seconds):
    """Convert seconds to H:M:S format"""
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    parts = []
    if h: parts.append(f"{h}h")
    if m: parts.append(f"{m}m")
    if s or not parts: parts.append(f"{s}s")
    return " ".join(parts)

def parse_time_input(user_input):
    """Parse input like '10s', '5m', '1h', '1h30m10s' into seconds"""
    user_input = user_input.lower().replace(" ", "")
    if user_input.isdigit():
        return int(user_input) # assume seconds if just a number

    total = 0
    num = ""
    for char in user_input:
        if char.isdigit():
            num += char
        elif char in "hms" and num:
            if char == "h": total += int(num) * 3600
            elif char == "m": total += int(num) * 60
            elif char == "s": total += int(num)
            num = ""
        else:
            continue
    return total

def play_sound():
    """Play alarm sound - tries multiple methods for cross-platform"""
    system = platform.system()

    # Method 1: Terminal bell - works everywhere
    print("\a", end="", flush=True)

    # Method 2: OS-specific sounds
    try:
        if system == "Windows":
            import winsound
            # Play Windows default exclamation sound 3 times
            for _ in range(3):
                winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
                time.sleep(0.5)
        elif system == "Darwin": # macOS
            os.system('afplay /System/Library/Sounds/Ping.aiff')
        else: # Linux
            # Try common sound players
            if os.system('which paplay > /dev/null 2>&1') == 0:
                os.system('paplay /usr/share/sounds/freedesktop/stereo/alarm-clock-elapsed.oga')
            elif os.system('which aplay > /dev/null 2>&1') == 0:
                os.system('aplay /usr/share/sounds/alsa/Front_Center.wav')
            else:
                # Fallback: terminal bell spam
                for _ in range(10):
                    print("\a", end="", flush=True)
                    time.sleep(0.2)
    except:
        # If all else fails, spam terminal bell
        for _ in range(10):
            print("\a", end="", flush=True)
            time.sleep(0.2)

def countdown(seconds):
    """Show countdown timer"""
    try:
        while seconds:
            mins, secs = divmod(seconds, 60)
            hours, mins = divmod(mins, 60)
            timer = f"{hours:02d}:{mins:02d}:{secs:02d}"
            print(f"\rAlarm in: {timer}", end="", flush=True)
            time.sleep(1)
            seconds -= 1
        print(f"\r{' ' * 20}\r", end="") # Clear line
    except KeyboardInterrupt:
        print("\nAlarm cancelled.")
        sys.exit(0)

def main():
    print("=== Simple Alarm Clock ===")

    if len(sys.argv) > 1:
        user_input = sys.argv[1]
    else:
        user_input = input("Set alarm for (e.g. 10s, 5m, 1h30m): ")

    seconds = parse_time_input(user_input)

    if seconds <= 0:
        print("Invalid time. Use formats like: 10s, 5m, 1h, 1h30m")
        return

    print(f"Alarm set for {seconds_to_hms(seconds)} from now.")
    print("Press Ctrl+C to cancel\n")

    countdown(seconds)

    print("*** TIME'S UP! ***")
    play_sound()
    print("Alarm finished.")

if __name__ == "__main__":
    main()