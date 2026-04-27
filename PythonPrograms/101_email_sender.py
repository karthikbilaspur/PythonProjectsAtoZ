#!/usr/bin/env python3
"""
Automated Email Sender using smtplib
Send single or bulk emails via SMTP. Supports Gmail, Outlook, etc.
Usage: python email_sender.py
"""

import smtplib
import ssl
import csv
import getpass
import sys
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import os

# === SMTP CONFIGS ===
SMTP_CONFIGS = {
    "gmail": {
        "server": "smtp.gmail.com",
        "port": 587,
        "note": "Use App Password: https://myaccount.google.com/apppasswords"
    },
    "outlook": {
        "server": "smtp-mail.outlook.com",
        "port": 587,
        "note": "Use your normal password or App Password if 2FA enabled"
    },
    "yahoo": {
        "server": "smtp.mail.yahoo.com",
        "port": 587,
        "note": "Use App Password from Yahoo Account Security"
    }
}
# === END CONFIG ===

def send_email(sender_email, password, smtp_config, to_email, subject, body, attachment_path=None):
    """Send a single email"""
    msg = MIMEMultipart()
    msg["From"] = sender_email
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    # Add attachment if provided
    if attachment_path and os.path.exists(attachment_path):
        with open(attachment_path, "rb") as f:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(f.read())
        encoders.encode_base64(part)
        part.add_header("Content-Disposition", f"attachment; filename={os.path.basename(attachment_path)}")
        msg.attach(part)

    try:
        context = ssl.create_default_context()
        with smtplib.SMTP(smtp_config["server"], smtp_config["port"]) as server:
            server.starttls(context=context)
            server.login(sender_email, password)
            server.sendmail(sender_email, to_email, msg.as_string())
        return True, "Sent"
    except smtplib.SMTPAuthenticationError:
        return False, "Auth failed. Check email/password. For Gmail use App Password."
    except Exception as e:
        return False, f"Error: {e}"

def send_bulk_from_csv(sender_email, password, smtp_config, csv_file, subject, body_template):
    """Send bulk emails from CSV with columns: email, name"""
    if not os.path.exists(csv_file):
        print(f"ERROR: {csv_file} not found")
        return

    sent = 0
    failed = 0

    with open(csv_file, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            to_email = row.get("email", "").strip()
            name = row.get("name", "there").strip()

            if not to_email:
                continue

            # Personalize body: {name} gets replaced
            body = body_template.format(name=name, email=to_email)
            subject_p = subject.format(name=name, email=to_email)

            ok, status = send_email(sender_email, password, smtp_config, to_email, subject_p, body)
            print(f"{to_email}: {status}")

            if ok:
                sent += 1
            else:
                failed += 1

    print(f"\nDone. Sent: {sent}, Failed: {failed}")

def interactive_mode():
    print("=== Automated Email Sender ===")
    print("Available providers: gmail, outlook, yahoo, custom")
    provider = input("SMTP provider: ").strip().lower()

    if provider in SMTP_CONFIGS:
        config = SMTP_CONFIGS[provider]
        print(f"Note: {config['note']}")
    elif provider == "custom":
        server = input("SMTP server: ").strip()
        port = int(input("SMTP port (587 for TLS): ").strip() or 587)
        config = {"server": server, "port": port}
    else:
        print("Invalid provider")
        return

    sender_email = input("Your email: ").strip()
    password = getpass.getpass("Your password/app password: ")

    print("\n1. Send single email")
    print("2. Bulk send from CSV")
    mode = input("Choose [1-2]: ").strip()

    if mode == "1":
        to_email = input("To: ").strip()
        subject = input("Subject: ").strip()
        print("Body (end with empty line):")
        body_lines = []
        while True:
            line = input()
            if line == "":
                break
            body_lines.append(line)
        body = "\n".join(body_lines)

        attach = input("Attachment path (or Enter to skip): ").strip() or None

        print("\nSending...")
        ok, status = send_email(sender_email, password, config, to_email, subject, body, attach)
        print(status)

    elif mode == "2":
        csv_file = input("CSV file path [recipients.csv]: ").strip() or "recipients.csv"
        subject = input("Subject (use {name} to personalize): ").strip()
        print("Body template (use {name}, {email}. End with empty line):")
        body_lines = []
        while True:
            line = input()
            if line == "":
                break
            body_lines.append(line)
        body_template = "\n".join(body_lines)

        print("\nSending bulk emails...")
        send_bulk_from_csv(sender_email, password, config, csv_file, subject, body_template)

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--help":
        print("Quick send: python email_sender.py")
        print("Bulk CSV format: email,name")
        print("Example recipients.csv:")
        print("email,name")
        print("john@test.com,John")
        print("jane@test.com,Jane")
    else:
        interactive_mode()