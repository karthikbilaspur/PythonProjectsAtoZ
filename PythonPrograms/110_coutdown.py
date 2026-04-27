#!/usr/bin/env python3
"""
Countdown Timer
Set minutes/seconds, counts down to zero with notifications.
Usage: python countdown.py 5
       python countdown.py 1 30
"""

import time
import sys
import os
import argparse
import signal

try:
    from plyer import notification
    NOTIFY_AVAILABLE = True
except ImportError:
    NOTIFY_AVAILABLE = False

try:
    import winsound
    SOUND_AVAILABLE = True
    SOUND_PLATFORM = "win"
except ImportError:
    try:
        import os
        SOUND_AVAILABLE = True
        SOUND_PLATFORM = "unix"
    except:
        SOUND_AVAILABLE = False

try:
    import keyboard
    KEYBOARD_AVAILABLE = True
except ImportError:
    KEYBOARD_AVAILABLE = False

class CountdownTimer:
    def __init__(self, total_seconds, label="Timer"):
        self.total_seconds = total_seconds
        self.time_left = total_seconds
        self.label = label
        self.is_running = False
        self.is_paused = False
        self.start_time = None
        self.end_time = None

    def notify(self, title, message):
        """Desktop notification"""
        print(f"\n🔔 {title}: {message}")
        if NOTIFY_AVAILABLE:
            try:
                notification.notify(
                    title=title,
                    message=message,
                    app_name="Countdown Timer",
                    timeout=10
                )
            except:
                pass

    def play_sound(self):
        """Play alarm sound"""
        if not SOUND_AVAILABLE:
            return
        try:
            if SOUND_PLATFORM == "win":
                for _ in range(3):
                    winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
                    time.sleep(0.3)
            else: # unix
                for _ in range(3):
                    os.system('echo -e "\a"')
                    time.sleep(0.3)
        except:
            pass

    def format_time(self, seconds):
        """Format as HH:MM:SS or MM:SS"""
        h, remainder = divmod(int(seconds), 3600)
        m, s = divmod(remainder, 60)
        if h > 0:
            return f"{h:02d}:{m:02d}:{s:02d}"
        return f"{m:02d}:{s:02d}"

    def get_progress_bar(self, width=40):
        elapsed = self.total_seconds - self.time_left
        percent = elapsed / self.total_seconds if self.total_seconds > 0 else 0
        filled = int(width * percent)
        bar = "█" * filled + "░" * (width - filled)
        return f"|{bar}| {percent*100:.1f}%"

    def display(self):
        """Clear screen and show current state"""
        os.system('cls' if os.name == 'nt' else 'clear')
        print("=" * 60)
        print(f" COUNTDOWN: {self.label}")
        print("=" * 60)
        print(f"\n Time Remaining: {self.format_time(self.time_left)}")
        print(f" {self.get_progress_bar()}")

        if self.end_time:
            end_str = self.end_time.strftime("%H:%M:%S")
            print(f"\n Ends at: {end_str}")

        status = "⏸ PAUSED" if self.is_paused else "▶ RUNNING" if self.is_running else "⏹ STOPPED"
        print(f" Status: {status}")

        print("\n" + "-" * 60)
        if KEYBOARD_AVAILABLE:
            print(" Controls: [Space] Pause/Resume [R] Reset [Q] Quit")
        else:
            print(" Controls: [Ctrl+C] Quit")
        print("-" * 60)

    def start(self):
        self.is_running = True
        self.is_paused = False
        if not self.start_time:
            self.start_time = time.time()
            self.end_time = time.localtime(self.start_time + self.time_left)
            self.end_time = time.localtime(time.mktime(self.end_time))
        self.notify("Timer Started", f"{self.label}: {self.format_time(self.total_seconds)}")

    def pause(self):
        self.is_paused = not self.is_paused

    def reset(self):
        self.time_left = self.total_seconds
        self.is_paused = False
        self.is_running = False
        self.start_time = None
        self.end_time = None

    def complete(self):
        """Timer reached zero"""
        self.is_running = False
        self.time_left = 0
        self.display()
        self.notify("⏰ Time's Up!", f"{self.label} finished")
        self.play_sound()
        print("\n" + "=" * 60)
        print(" TIMER COMPLETE! ".center(60))
        print("=" * 60)

    def tick(self):
        """Called every second"""
        if not self.is_running or self.is_paused:
            return False

        if self.time_left > 0:
            self.time_left -= 1
            return True
        else:
            self.complete()
            return False

    def setup_hotkeys(self):
        if not KEYBOARD_AVAILABLE:
            return
        try:
            keyboard.add_hotkey('space', self.pause)
            keyboard.add_hotkey('r', self.reset)
            keyboard.add_hotkey('q', self.quit)
        except:
            pass

    def quit(self):
        self.is_running = False
        print("\n\nTimer stopped.")
        sys.exit(0)

    def run(self):
        self.setup_hotkeys()
        self.start()

        try:
            while self.is_running or not self.is_paused:
                self.display()
                if not self.tick():
                    break
                time.sleep(1)

            # Keep showing final screen until user quits
            while True:
                self.display()
                time.sleep(1)
        except KeyboardInterrupt:
            self.quit()

def parse_time_input(args):
    """Parse various time formats into seconds"""
    if len(args) == 0:
        return None

    if len(args) == 1:
        # Could be "5" for 5 min, "90" for 90 min, or "1:30" for 1m30s
        arg = args[0]
        if ":" in arg:
            parts = arg.split(":")
            if len(parts) == 2: # M:S
                return int(parts[0]) * 60 + int(parts[1])
            elif len(parts) == 3: # H:M:S
                return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
        else:
            return int(arg) * 60 # Assume minutes

    if len(args) == 2:
        # M S format: "1 30" = 1m 30s
        return int(args[0]) * 60 + int(args[1])

    if len(args) == 3:
        # H M S format
        return int(args[0]) * 3600 + int(args[1]) * 60 + int(args[2])

    return None

def main():
    parser = argparse.ArgumentParser(
        description="Countdown Timer",
        epilog="Examples: python countdown.py 5 | python countdown.py 1 30 | python countdown.py 1:30:00"
    )
    parser.add_argument("time", nargs="*", help="Time: minutes OR M S OR H M S OR M:S OR H:M:S")
    parser.add_argument("-l", "--label", default="Timer", help="Label for this timer")
    parser.add_argument("--no-sound", action="store_true", help="Disable sound")
    args = parser.parse_args()

    if not args.time:
        print("Enter time:")
        print("Examples: 5 (5min), 1 30 (1m30s), 1:30:00 (1h30m)")
        user_input = input("> ").strip().split()
        seconds = parse_time_input(user_input)
    else:
        seconds = parse_time_input(args.time)

    if not seconds or seconds <= 0:
        print("Invalid time. Use: 5 OR 1 30 OR 1:30 OR 1:30:00")
        return

    global SOUND_AVAILABLE
    if args.no_sound:
        SOUND_AVAILABLE = False

    if not NOTIFY_AVAILABLE:
        print("Note: Install 'plyer' for desktop notifications: pip install plyer\n")
        time.sleep(1)
    if not KEYBOARD_AVAILABLE:
        print("Note: Install 'keyboard' for hotkeys: pip install keyboard\n")
        time.sleep(1)

    timer = CountdownTimer(seconds, args.label)
    timer.run()

def signal_handler(sig, frame):
    print("\n\nTimer interrupted.")
    sys.exit(0)

if __name__ == "__main__":
    signal.signal(signal.SIGINT, signal_handler)
    main()