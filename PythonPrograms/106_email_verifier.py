#!/usr/bin/env python3
"""
Bulk Email Verifier
Checks email format with regex and validates domain has MX records.
Usage: python email_verifier.py emails.txt
"""

import re
import sys
import csv
import argparse
import socket
from concurrent.futures import ThreadPoolExecutor, as_completed

# Regex per RFC 5322 simplified - covers 99% of real emails
EMAIL_REGEX = re.compile(
    r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
)

def is_valid_format(email):
    """Check basic RFC format"""
    if not email or len(email) > 254:
        return False
    if not EMAIL_REGEX.match(email):
        return False
    # Local part max 64 chars
    local = email.split("@")[0]
    if len(local) > 64:
        return False
    # No consecutive dots
    if ".." in email:
        return False
    return True

def has_mx_record(domain):
    """Check if domain has MX record for receiving mail"""
    try:
        socket.getaddrinfo(domain, None)
        answers = socket.getaddrinfo(domain, 25, socket.AF_INET, socket.SOCK_STREAM)
        if answers:
            return True
    except socket.gaierror:
        pass

    # Try MX lookup via DNS query
    try:
        import dns.resolver
        mx_records = dns.resolver.resolve(domain, "MX")
        return len(mx_records) > 0
    except ImportError:
        # Fallback: just check if domain resolves
        try:
            socket.gethostbyname(domain)
            return True
        except:
            return False
    except:
        return False

def verify_email(email, check_mx=True):
    """Return status: valid, invalid_format, no_mx"""
    email = email.strip().lower()
    if not email:
        return "empty", email

    if not is_valid_format(email):
        return "invalid_format", email

    if check_mx:
        domain = email.split("@")[1]
        if not has_mx_record(domain):
            return "no_mx", email

    return "valid", email

def load_emails(filepath):
    """Load emails from txt or csv"""
    emails = []
    try:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            if filepath.endswith(".csv"):
                reader = csv.reader(f)
                for row in reader:
                    for cell in row:
                        if "@" in cell:
                            emails.append(cell.strip())
            else: # txt, one per line
                for line in f:
                    line = line.strip()
                    if "@" in line:
                        # Handle "Name <email>" format
                        if "<" in line and ">" in line:
                            email = line.split("<")[1].split(">")[0]
                            emails.append(email.strip())
                        else:
                            emails.append(line)
    except Exception as e:
        print(f"Error reading {filepath}: {e}")
        sys.exit(1)
    return list(set(emails)) # dedupe

def save_results(results, base_name):
    """Save valid, invalid_format, no_mx to separate files"""
    buckets = {"valid": [], "invalid_format": [], "no_mx": []}
    for status, email in results:
        buckets[status].append(email)

    for status, emails in buckets.items():
        if emails:
            fname = f"{base_name}_{status}.txt"
            with open(fname, "w", encoding="utf-8") as f:
                f.write("\n".join(emails))
            print(f"Saved {len(emails)} to {fname}")

def main():
    parser = argparse.ArgumentParser(description="Bulk email format + MX verifier")
    parser.add_argument("file", nargs="?", help="Input file: emails.txt or emails.csv")
    parser.add_argument("--no-mx", action="store_true", help="Skip MX check, format only")
    parser.add_argument("--workers", type=int, default=20, help="Threads for MX lookup")
    parser.add_argument("-o", "--output", default="results", help="Output file prefix")
    args = parser.parse_args()

    filepath = args.file or input("Enter path to email file: ").strip()
    if not filepath:
        print("No file provided")
        return

    emails = load_emails(filepath)
    if not emails:
        print("No emails found in file")
        return

    print(f"Loaded {len(emails)} unique emails. Verifying...")
    check_mx = not args.no_mx

    if not check_mx:
        print("MX check disabled - format only")
    else:
        try:
            import dns.resolver
        except ImportError:
            print("Note: Install dnspython for better MX checks: pip install dnspython")
            print("Falling back to basic DNS resolve\n")

    results = []
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {executor.submit(verify_email, e, check_mx): e for e in emails}
        for i, future in enumerate(as_completed(futures), 1):
            status, email = future.result()
            results.append((status, email))
            if i % 50 == 0:
                print(f"Progress: {i}/{len(emails)}")

    # Summary
    counts = {"valid": 0, "invalid_format": 0, "no_mx": 0}
    for status, _ in results:
        counts[status] += 1

    print("\n=== Results ===")
    print(f"Valid: {counts['valid']}")
    print(f"Invalid format: {counts['invalid_format']}")
    if check_mx:
        print(f"No MX record: {counts['no_mx']}")
    print(f"Total: {len(emails)}")

    save_results(results, args.output)

if __name__ == "__main__":
    main()