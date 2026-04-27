#!/usr/bin/env python3
"""
Birthday Reminder Pro
Checks birthdays.txt, sends desktop + optional email alerts, logs to file.
Usage: python birthday_reminder.py [options]
"""

import os
import sys
import argparse
import smtplib
import ssl
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from plyer import notification

# === DEFAULT CONFIG ===
BIRTHDAY_FILE = "birthdays.txt"
LOG_FILE = "birthday_log.txt"
CHECK_DAYS_AHEAD = 7 # Warn 7 days ahead by default
ENABLE_EMAIL = False # Set True and fill SMTP settings below
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SENDER_EMAIL = "you@gmail.com"
SENDER_PASS = "your_app_password" # Gmail App Password
RECIPIENT_EMAIL = "you@gmail.com"
# === END CONFIG ===

def log_message(msg):
    """Append to log file + print"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] {msg}"
    print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")

def send_notification(title, message):
    """Desktop notification"""
    try:
        notification.notify(
            title=title,
            message=message,
            app_name="Birthday Reminder",
            timeout=15
        )
    except Exception as e:
        log_message(f"Desktop notification failed: {e}")
    log_message(f"NOTIFY: {title} - {message}")

def send_email(subject, body):
    """Send email alert if enabled"""
    if not ENABLE_EMAIL:
        return
    try:
        msg = MIMEText(body, "plain")
        msg["Subject"] = subject
        msg["From"] = SENDER_EMAIL
        msg["To"] = RECIPIENT_EMAIL

        context = ssl.create_default_context()
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls(context=context)
            server.login(SENDER_EMAIL, SENDER_PASS)
            server.sendmail(SENDER_EMAIL, RECIPIENT_EMAIL, msg.as_string())
        log_message(f"Email sent: {subject}")
    except Exception as e:
        log_message(f"Email failed: {e}")

def parse_date(date_str):
    parts = date_str.strip().split("-")
    if len(parts) == 2:
        return int(parts[0]), int(parts[1]), None
    elif len(parts) == 3:
        return int(parts[0]), int(parts[1]), int(parts[2])
    return None, None, None

def next_birthday(month, day):
    """Return next occurrence of this birthday as date object"""
    today = datetime.now().date()
    try:
        this_year = datetime(today.year, month, day).date()
    except ValueError: # Feb 29
        this_year = datetime(today.year, month, 28).date()

    if this_year >= today:
        return this_year
    else:
        try:
            return datetime(today.year + 1, month, day).date()
        except ValueError:
            return datetime(today.year + 1, month, 28).date()

def load_birthdays():
    if not os.path.exists(BIRTHDAY_FILE):
        log_message(f"ERROR: {BIRTHDAY_FILE} not found")
        return []

    people = []
    with open(BIRTHDAY_FILE, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            try:
                parts = [p.strip() for p in line.split(",")]
                name = parts[0]
                month, day, year = parse_date(parts[1])
                if not month or not day:
                    continue
                bday = next_birthday(month, day)
                days_until = (bday - today).days if (today := datetime.now().date()) else 0
                days_until = (bday - datetime.now().date()).days
                age = datetime.now().year - year if year else None
                people.append({
                    "name": name,
                    "date": bday,
                    "days_until": days_until,
                    "age": age,
                    "mm_dd": f"{month:02d}-{day:02d}"
                })
            except Exception as e:
                log_message(f"Skipping line {line_num}: {line} | {e}")
    return sorted(people, key=lambda x: x["days_until"])

def check_and_alert(people, days_ahead, no_notify=False):
    today_reminders = []
    upcoming_reminders = []

    for p in people:
        if p["days_until"] == 0:
            today_reminders.append(p)
        elif 0 < p["days_until"] <= days_ahead:
            upcoming_reminders.append(p)

    # Alert for today
    for p in today_reminders:
        age_str = f" turns {p['age']}!" if p["age"] else "!"
        title = "🎉 Birthday Today!"
        msg = f"{p['name']}{age_str}"
        if not no_notify:
            send_notification(title, msg)
        send_email(title, msg)

    # Alert for upcoming
    if upcoming_reminders:
        lines = []
        for p in upcoming_reminders:
            age_str = f" (turns {p['age'] + 1})" if p["age"] else ""
            day_str = "tomorrow" if p["days_until"] == 1 else f"in {p['days_until']} days"
            lines.append(f"• {p['name']}{age_str} {day_str} on {p['mm_dd']}")

        summary = f"Upcoming birthdays:\n" + "\n".join(lines)
        if not no_notify:
            send_notification(f"{len(upcoming_reminders)} Upcoming Birthdays", summary)
        send_email("Upcoming Birthday Reminder", summary)

    return today_reminders, upcoming_reminders

def list_all(people):
    print("\nAll birthdays sorted by next occurrence:")
    print(f"{'Name':<20} {'Date':<12} {'Days':<6} {'Age'}")
    print("-" * 50)
    for p in people:
        age_str = str(p["age"]) if p["age"] else "-"
        days_str = "TODAY" if p["days_until"] == 0 else str(p["days_until"])
        print(f"{p['name']:<20} {p['date'].strftime('%b %d'):<12} {days_str:<6} {age_str}")
    print("-" * 50)

def main():
    parser = argparse.ArgumentParser(description="Birthday Reminder")
    parser.add_argument("--days", type=int, default=CHECK_DAYS_AHEAD, help="Check N days ahead")
    parser.add_argument("--list", action="store_true", help="List all upcoming birthdays and exit")
    parser.add_argument("--no-notify", action="store_true", help="Skip desktop popup, log/email only")
    parser.add_argument("--test-email", action="store_true", help="Send test email and exit")
    args = parser.parse_args()

    if args.test_email:
        send_email("Test from Birthday Reminder", "If you see this, email config works!")
        return

    people = load_birthdays()
    if not people:
        log_message("No birthdays found in file.")
        return

    if args.list:
        list_all(people)
        return

    log_message(f"Checking birthdays. Window: {args.days} days ahead")
    today, upcoming = check_and_alert(people, args.days, args.no_notify)

    if not today and not upcoming:
        log_message("No birthdays today or upcoming in range.")
    else:
        log_message(f"Found {len(today)} today, {len(upcoming)} upcoming.")

if __name__ == "__main__":
    # Create sample file if missing
    if not os.path.exists(BIRTHDAY_FILE):
        with open(BIRTHDAY_FILE, "w") as f:
            f.write("# Name,MM-DD or Name,MM-DD-YYYY\n")
            f.write("Alice,03-15\n")
            f.write("Bob,12-01-1990\n")
        print(f"Created sample {BIRTHDAY_FILE}. Edit it and run again.")
    else:
        main()