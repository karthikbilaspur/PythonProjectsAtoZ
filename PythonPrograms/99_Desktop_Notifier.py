#!/usr/bin/env python3
"""
Desktop Notifier using plyer
Pop up reminders at set intervals or specific times.
Usage: python desktop_notifier.py
"""

import time
import sys
from plyer import notification
from datetime import datetime, timedelta

def send_notification(title, message):
    """Send a desktop notification"""
    try:
        notification.notify(
            title=title,
            message=message,
            app_name="Python Notifier",
            timeout=10 # seconds the notification stays
        )
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Sent: {title} - {message}")
    except Exception as e:
        print(f"Failed to send notification: {e}")
        print("Make sure you have a notification backend installed.")

def parse_time_input(user_input):
    """Parse '10s', '5m', '1h' into seconds"""
    user_input = user_input.lower().replace(" ", "")
    if user_input.isdigit():
        return int(user_input)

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
    return total

def schedule_reminder():
    """Interactive setup for reminder"""
    print("=== Desktop Notifier ===")
    print("1. One-time reminder after delay")
    print("2. Repeating reminder every X time")
    print("3. Remind at specific time HH:MM")

    choice = input("\nChoose mode [1-3]: ").strip()

    if choice == "1":
        delay = input("Remind me in (e.g. 10s, 5m, 1h): ")
        seconds = parse_time_input(delay)
        title = input("Notification title: ") or "Reminder"
        message = input("Message: ") or "Time's up!"

        print(f"\nReminder set for {seconds} seconds from now...")
        time.sleep(seconds)
        send_notification(title, message)

    elif choice == "2":
        interval = input("Repeat every (e.g. 30m, 1h): ")
        seconds = parse_time_input(interval)
        title = input("Notification title: ") or "Reminder"
        message = input("Message: ") or "Don't forget!"

        if seconds < 10:
            print("Minimum interval is 10 seconds.")
            return

        print(f"\nRepeating reminder every {seconds}s. Press Ctrl+C to stop.\n")
        count = 1
        try:
            while True:
                time.sleep(seconds)
                send_notification(f"{title} #{count}", message)
                count += 1
        except KeyboardInterrupt:
            print("\nReminder stopped.")

    elif choice == "3":
        time_str = input("Remind me at HH:MM (24h format): ")
        try:
            target = datetime.strptime(time_str, "%H:%M").time()
        except ValueError:
            print("Invalid format. Use HH:MM like 14:30")
            return

        title = input("Notification title: ") or "Reminder"
        message = input("Message: ") or "It's time!"

        now = datetime.now()
        target_dt = datetime.combine(now.date(), target)
        if target_dt <= now:
            target_dt += timedelta(days=1) # Next day if time already passed

        seconds = (target_dt - now).total_seconds()
        print(f"\nReminder set for {target_dt.strftime('%H:%M')}, {int(seconds)}s from now...")
        time.sleep(seconds)
        send_notification(title, message)
    else:
        print("Invalid choice.")

def quick_reminder():
    """Quick mode via command line args: python script.py 5m 'Drink water'"""
    if len(sys.argv) >= 2:
        delay = parse_time_input(sys.argv[1])
        message = " ".join(sys.argv[2:]) if len(sys.argv) > 2 else "Reminder!"
        print(f"Reminder in {delay}s: {message}")
        time.sleep(delay)
        send_notification("Reminder", message)
        return True
    return False

if __name__ == "__main__":
    # Quick mode: python desktop_notifier.py 10m 'Stand up and stretch'
    if not quick_reminder():
        schedule_reminder()