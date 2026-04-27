#!/usr/bin/env python3
"""
Pomodoro Timer
25 min work, 5 min break cycles. Desktop notifications + sound.
Usage: python pomodoro.py
Hotkeys: Space=pause/resume, S=skip, R=reset, Q=quit
"""

import time
import sys
import os
import json
import argparse
from datetime import datetime, timedelta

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

# === CONFIG ===
WORK_MINUTES = 25
SHORT_BREAK_MINUTES = 5
LONG_BREAK_MINUTES = 15
CYCLES_BEFORE_LONG_BREAK = 4
AUTO_START_BREAKS = True
AUTO_START_WORK = False
PLAY_SOUND = True
STATS_FILE = "pomodoro_stats.json"
# === END CONFIG ===

class PomodoroTimer:
    def __init__(self):
        self.work_duration = WORK_MINUTES * 60
        self.short_break_duration = SHORT_BREAK_MINUTES * 60
        self.long_break_duration = LONG_BREAK_MINUTES * 60
        self.cycles_before_long = CYCLES_BEFORE_LONG_BREAK

        self.current_mode = "work" # work, short_break, long_break
        self.time_left = self.work_duration
        self.is_running = False
        self.is_paused = False
        self.completed_cycles = 0
        self.session_start = datetime.now()
        self.stats = self.load_stats()
        self.today_key = datetime.now().strftime("%Y-%m-%d")

        if self.today_key not in self.stats:
            self.stats[self.today_key] = {"work_sessions": 0, "total_work_min": 0, "breaks": 0}

    def load_stats(self):
        if os.path.exists(STATS_FILE):
            try:
                with open(STATS_FILE, "r") as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def save_stats(self):
        try:
            with open(STATS_FILE, "w") as f:
                json.dump(self.stats, f, indent=2)
        except Exception as e:
            print(f"Error saving stats: {e}")

    def notify(self, title, message):
        """Desktop notification"""
        print(f"\n🔔 {title}: {message}")
        if NOTIFY_AVAILABLE:
            try:
                notification.notify(
                    title=title,
                    message=message,
                    app_name="Pomodoro Timer",
                    timeout=10
                )
            except:
                pass

    def play_sound(self, sound_type="complete"):
        """Play sound: complete, start, tick"""
        if not PLAY_SOUND or not SOUND_AVAILABLE:
            return
        try:
            if SOUND_PLATFORM == "win":
                if sound_type == "complete":
                    winsound.MessageBeep(winsound.MB_ICONASTERISK)
                    time.sleep(0.2)
                    winsound.MessageBeep(winsound.MB_ICONASTERISK)
                elif sound_type == "start":
                    winsound.MessageBeep(winsound.MB_OK)
            else: # unix
                if sound_type == "complete":
                    os.system('echo -e "\a"; sleep 0.2; echo -e "\a"')
                elif sound_type == "start":
                    os.system('echo -e "\a"')
        except:
            pass

    def format_time(self, seconds):
        m, s = divmod(int(seconds), 60)
        return f"{m:02d}:{s:02d}"

    def get_progress_bar(self, width=30):
        total = self.get_current_duration()
        elapsed = total - self.time_left
        percent = elapsed / total if total > 0 else 0
        filled = int(width * percent)
        bar = "█" * filled + "░" * (width - filled)
        return f"|{bar}| {percent*100:.0f}%"

    def get_current_duration(self):
        if self.current_mode == "work":
            return self.work_duration
        elif self.current_mode == "short_break":
            return self.short_break_duration
        else:
            return self.long_break_duration

    def get_mode_display(self):
        icons = {"work": "🍅", "short_break": "☕", "long_break": "🌴"}
        names = {"work": "WORK", "short_break": "SHORT BREAK", "long_break": "LONG BREAK"}
        return f"{icons[self.current_mode]} {names[self.current_mode]}"

    def display(self):
        """Clear screen and show current state"""
        os.system('cls' if os.name == 'nt' else 'clear')
        print("=" * 60)
        print(f" POMODORO TIMER - Cycle {self.completed_cycles + 1}/{self.cycles_before_long}")
        print("=" * 60)
        print(f"\n {self.get_mode_display()}")
        print(f"\n Time: {self.format_time(self.time_left)}")
        print(f" {self.get_progress_bar()}")
        print(f"\n Status: {'⏸ PAUSED' if self.is_paused else '▶ RUNNING' if self.is_running else '⏹ STOPPED'}")

        today_stats = self.stats[self.today_key]
        print(f"\n Today: {today_stats['work_sessions']} sessions, {today_stats['total_work_min']} min worked")
        print(f" Total cycles completed: {self.completed_cycles}")

        print("\n" + "-" * 60)
        print(" Controls: [Space] Pause/Resume [S] Skip [R] Reset [Q] Quit")
        print("-" * 60)

    def start_timer(self):
        self.is_running = True
        self.is_paused = False
        if self.current_mode == "work":
            self.play_sound("start")

    def pause_timer(self):
        self.is_paused = not self.is_paused

    def reset_timer(self):
        self.time_left = self.get_current_duration()
        self.is_paused = False
        self.is_running = False

    def skip_phase(self):
        self.time_left = 0
        self.is_paused = False

    def complete_phase(self):
        """Handle end of work/break"""
        self.play_sound("complete")

        if self.current_mode == "work":
            # Completed work session
            self.stats[self.today_key]["work_sessions"] += 1
            self.stats[self.today_key]["total_work_min"] += WORK_MINUTES
            self.completed_cycles += 1
            self.save_stats()

            # Decide break type
            if self.completed_cycles % self.cycles_before_long == 0:
                self.current_mode = "long_break"
                self.time_left = self.long_break_duration
                self.notify("Work Complete!", f"Time for a long break: {LONG_BREAK_MINUTES} min 🌴")
            else:
                self.current_mode = "short_break"
                self.time_left = self.short_break_duration
                self.notify("Work Complete!", f"Time for a short break: {SHORT_BREAK_MINUTES} min ☕")

            if AUTO_START_BREAKS:
                self.is_paused = False
            else:
                self.is_paused = True

        else:
            # Completed break
            self.stats[self.today_key]["breaks"] += 1
            self.save_stats()
            self.current_mode = "work"
            self.time_left = self.work_duration
            self.notify("Break Over!", f"Back to work: {WORK_MINUTES} min 🍅")

            if AUTO_START_WORK:
                self.is_paused = False
            else:
                self.is_paused = True

    def tick(self):
        """Called every second"""
        if not self.is_running or self.is_paused:
            return

        if self.time_left > 0:
            self.time_left -= 1
        else:
            self.complete_phase()

    def setup_hotkeys(self):
        if not KEYBOARD_AVAILABLE:
            return
        try:
            keyboard.add_hotkey('space', self.pause_timer)
            keyboard.add_hotkey('s', self.skip_phase)
            keyboard.add_hotkey('r', self.reset_timer)
            keyboard.add_hotkey('q', self.quit)
        except:
            pass

    def quit(self):
        self.is_running = False
        self.save_stats()
        print("\n\nSaving stats and exiting...")
        sys.exit(0)

    def run(self):
        self.setup_hotkeys()
        self.start_timer()
        self.notify("Pomodoro Started", f"Work session: {WORK_MINUTES} min")

        try:
            while True:
                self.display()
                self.tick()
                time.sleep(1)
        except KeyboardInterrupt:
            self.quit()

def show_stats():
    """Show historical stats"""
    if not os.path.exists(STATS_FILE):
        print("No stats file found. Run the timer first.")
        return

    with open(STATS_FILE, "r") as f:
        stats = json.load(f)

    print("\n=== Pomodoro Stats ===\n")
    total_sessions = sum(day["work_sessions"] for day in stats.values())
    total_min = sum(day["total_work_min"] for day in stats.values())
    total_hours = total_min / 60

    print(f"Total work sessions: {total_sessions}")
    print(f"Total time: {total_min} min ({total_hours:.1f} hours)")
    print(f"\nLast 7 days:")
    print(f"{'Date':<12} {'Sessions':<10} {'Minutes':<10}")
    print("-" * 35)

    sorted_days = sorted(stats.items(), reverse=True)[:7]
    for date, data in sorted_days:
        print(f"{date:<12} {data['work_sessions']:<10} {data['total_work_min']:<10}")

def main():
    parser = argparse.ArgumentParser(description="Pomodoro Timer")
    parser.add_argument("--work", type=int, default=WORK_MINUTES, help="Work minutes")
    parser.add_argument("--short", type=int, default=SHORT_BREAK_MINUTES, help="Short break minutes")
    parser.add_argument("--long", type=int, default=LONG_BREAK_MINUTES, help="Long break minutes")
    parser.add_argument("--cycles", type=int, default=CYCLES_BEFORE_LONG_BREAK, help="Cycles before long break")
    parser.add_argument("--stats", action="store_true", help="Show stats and exit")
    parser.add_argument("--no-sound", action="store_true", help="Disable sound")
    args = parser.parse_args()

    if args.stats:
        show_stats()
        return

    global WORK_MINUTES, SHORT_BREAK_MINUTES, LONG_BREAK_MINUTES, CYCLES_BEFORE_LONG_BREAK, PLAY_SOUND
    WORK_MINUTES = args.work
    SHORT_BREAK_MINUTES = args.short
    LONG_BREAK_MINUTES = args.long
    CYCLES_BEFORE_LONG_BREAK = args.cycles
    PLAY_SOUND = not args.no_sound

    if not NOTIFY_AVAILABLE:
        print("Note: Install 'plyer' for desktop notifications: pip install plyer")
    if not KEYBOARD_AVAILABLE:
        print("Note: Install 'keyboard' for hotkeys: pip install keyboard")
        print("Use Ctrl+C to quit\n")
        time.sleep(2)

    timer = PomodoroTimer()
    timer.run()

if __name__ == "__main__":
    main()