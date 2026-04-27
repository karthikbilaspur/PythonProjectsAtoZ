#!/usr/bin/env python3
"""
Wi-Fi Password Viewer Pro - Windows only
Lists saved Wi-Fi networks, passwords, QR codes, and exports.
Run as Administrator to see passwords.
Usage: python wifi_passwords.py [options]
"""

import subprocess
import sys
import re
import argparse
import json
import os
import ctypes
from datetime import datetime

try:
    import qrcode
    QR_AVAILABLE = True
except ImportError:
    QR_AVAILABLE = False

# === CONFIG ===
SAVE_FOLDER = "wifi_exports"
MASK_PASSWORDS = True # Set False to show full passwords by default
# === END CONFIG ===

def is_admin():
    """Check if running as administrator"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def run_cmd(cmd):
    """Run command and return output"""
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='ignore'
        )
        return result.stdout
    except Exception as e:
        return ""

def get_profiles():
    """Get all saved Wi-Fi profile names"""
    output = run_cmd('netsh wlan show profiles')
    profiles = re.findall(r'All User Profile\s*:\s(.*)', output)
    return [p.strip() for p in profiles if p.strip()]

def get_profile_details(profile):
    """Get password + security type for profile"""
    cmd = f'netsh wlan show profile name="{profile}" key=clear'
    output = run_cmd(cmd)

    # Password
    pwd_match = re.search(r'Key Content\s*:\s(.*)', output)
    password = pwd_match.group(1).strip() if pwd_match else None

    # Security type
    sec_match = re.search(r'Authentication\s*:\s(.*)', output)
    security = sec_match.group(1).strip() if sec_match else "Unknown"

    # Check if open
    if "Security key : Absent" in output:
        password = "[Open network]"
        security = "Open"

    if password is None and not is_admin():
        password = "[Run as Admin]"

    return password, security

def get_current_wifi():
    """Get currently connected SSID"""
    output = run_cmd('netsh wlan show interfaces')
    match = re.search(r'SSID\s*:\s(.*)', output)
    if match and match.group(1).strip()!= "":
        return match.group(1).strip()
    return None

def mask_password(pwd):
    """Mask password like mysec***123"""
    if not pwd or pwd.startswith("["):
        return pwd
    if len(pwd) <= 4:
        return "*" * len(pwd)
    return pwd[:3] + "*" * (len(pwd) - 6) + pwd[-3:]

def generate_qr(ssid, password, security):
    """Generate Wi-Fi QR code"""
    if not QR_AVAILABLE:
        return None
    if password.startswith("[") or password == "":
        return None

    # Format: WIFI:T:WPA;S:ssid;P:password;;
    auth_type = "WPA" if "WPA" in security else "nopass" if security == "Open" else "WEP"
    if security == "Open":
        qr_data = f"WIFI:T:nopass;S:{ssid};;"
    else:
        qr_data = f"WIFI:T:{auth_type};S:{ssid};P:{password};;"

    setup_folder()
    filename = os.path.join(SAVE_FOLDER, f"{sanitize_filename(ssid)}_qr.png")
    try:
        img = qrcode.make(qr_data)
        img.save(filename)
        return filename
    except:
        return None

def sanitize_filename(name):
    invalid = '<>:"/\\|?*'
    for char in invalid:
        name = name.replace(char, "_")
    return name[:100]

def setup_folder():
    if not os.path.exists(SAVE_FOLDER):
        os.makedirs(SAVE_FOLDER)

def export_json(data):
    """Export all profiles to JSON"""
    setup_folder()
    filepath = os.path.join(SAVE_FOLDER, f"wifi_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return filepath

def export_txt(data):
    """Export all profiles to TXT"""
    setup_folder()
    filepath = os.path.join(SAVE_FOLDER, f"wifi_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(f"Wi-Fi Password Backup - {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
        f.write("=" * 70 + "\n\n")
        for item in data:
            f.write(f"SSID: {item['ssid']}\n")
            f.write(f"Password: {item['password']}\n")
            f.write(f"Security: {item['security']}\n")
            f.write(f"Connected: {item['connected']}\n")
            f.write("-" * 70 + "\n")
    return filepath

def main():
    parser = argparse.ArgumentParser(description="View saved Wi-Fi passwords on Windows")
    parser.add_argument("-s", "--search", help="Search for specific SSID")
    parser.add_argument("-c", "--current", action="store_true", help="Show only current network")
    parser.add_argument("--show", action="store_true", help="Show full passwords instead of masked")
    parser.add_argument("--qr", action="store_true", help="Generate QR codes for each network")
    parser.add_argument("--json", action="store_true", help="Export to JSON")
    parser.add_argument("--txt", action="store_true", help="Export to TXT")
    parser.add_argument("--csv", action="store_true", help="Output as CSV")
    args = parser.parse_args()

    if sys.platform!= "win32":
        print("ERROR: This script only works on Windows")
        return

    if not is_admin():
        print("WARNING: Not running as Administrator. Passwords will be hidden.")
        print("Right-click Command Prompt -> 'Run as administrator' to see passwords.\n")

    profiles = get_profiles()
    if not profiles:
        print("No saved Wi-Fi profiles found")
        return

    current = get_current_wifi()

    # Filter
    if args.current and current:
        profiles = [p for p in profiles if p == current]
    elif args.search:
        profiles = [p for p in profiles if args.search.lower() in p.lower()]

    if not profiles:
        print("No matching profiles found")
        return

    # Collect data
    all_data = []
    for profile in profiles:
        pwd, security = get_profile_details(profile)
        display_pwd = pwd if args.show or not MASK_PASSWORDS else mask_password(pwd)
        all_data.append({
            "ssid": profile,
            "password": pwd,
            "display_password": display_pwd,
            "security": security,
            "connected": profile == current,
            "qr_file": None
        })

    # Generate QR codes if requested
    if args.qr and QR_AVAILABLE:
        print("Generating QR codes...")
        for item in all_data:
            qr_path = generate_qr(item["ssid"], item["password"], item["security"])
            if qr_path:
                item["qr_file"] = qr_path
    elif args.qr and not QR_AVAILABLE:
        print("Note: Install qrcode to generate QR codes: pip install qrcode[pil]\n")

    # CSV output
    if args.csv:
        print("SSID,Password,Security,Connected,QR_File")
        for item in all_data:
            ssid = f'"{item["ssid"]}"' if "," in item["ssid"] else item["ssid"]
            pwd = f'"{item["display_password"]}"' if "," in item["display_password"] else item["display_password"]
            qr = item["qr_file"] or ""
            print(f"{ssid},{pwd},{item['security']},{item['connected']},{qr}")
        return

    # Table output
    print(f"Found {len(all_data)} saved Wi-Fi network(s)")
    if MASK_PASSWORDS and not args.show:
        print("Passwords masked. Use --show to reveal.\n")
    else:
        print()

    print(f"{'SSID':<28} {'Password':<24} {'Security':<12} {'Status':<10} {'QR'}")
    print("-" * 90)

    for item in all_data:
        status = "Connected" if item["connected"] else ""
        qr_status = "Yes" if item["qr_file"] else "-"
        print(f"{item['ssid']:<28} {item['display_password']:<24} {item['security']:<12} {status:<10} {qr_status}")

    # Exports
    if args.json:
        path = export_json(all_data)
        print(f"\nExported JSON: {path}")
    if args.txt:
        path = export_txt(all_data)
        print(f"\nExported TXT: {path}")
    if args.qr and QR_AVAILABLE:
        print(f"QR codes saved to: {os.path.abspath(SAVE_FOLDER)}/")

if __name__ == "__main__":
    main()