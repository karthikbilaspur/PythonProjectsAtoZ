import json
import os
import re
from datetime import datetime
from collections import Counter
from urllib.parse import urlparse

HISTORY_FILE = "email_slicer_history.json"
COMMON_DOMAINS_FILE = "common_domains.json"

class EmailSlicer:
    """Full featured email slicer with validation and stats"""

    def __init__(self):
        self.history = self.load_history()
        self.common_domains = self.load_common_domains()
        self.last_slice = None

    def load_history(self):
        """Load past slices from file"""
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r") as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return []
        return []

    def save_history(self):
        """Save history to JSON"""
        with open(HISTORY_FILE, "w") as f:
            json.dump(self.history[-500:], f, indent=2)

    def load_common_domains(self):
        """Load common email providers for categorization"""
        default_domains = {
            "gmail.com": "Google Gmail",
            "yahoo.com": "Yahoo Mail",
            "outlook.com": "Microsoft Outlook",
            "hotmail.com": "Microsoft Hotmail",
            "icloud.com": "Apple iCloud",
            "protonmail.com": "Proton Mail",
            "aol.com": "AOL Mail",
            "zoho.com": "Zoho Mail",
            "yandex.com": "Yandex Mail",
            "mail.com": "Mail.com"
        }
        if os.path.exists(COMMON_DOMAINS_FILE):
            try:
                with open(COMMON_DOMAINS_FILE, 'r') as f:
                    loaded = json.load(f)
                    default_domains.update(loaded)
                    return default_domains
            except:
                return default_domains
        return default_domains

    def add_to_history(self, data):
        """Record a slice with timestamp"""
        entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            **data
        }
        self.history.append(entry)
        self.save_history()
        self.last_slice = data

    def display_menu(self):
        """Main menu"""
        print("\n" + "="*60)
        print(" EMAIL SLICER DELUXE")
        print("="*60)
        if self.last_slice:
            email = self.last_slice.get('email', 'N/A')
            user = self.last_slice.get('username', 'N/A')
            domain = self.last_slice.get('domain', 'N/A')
            display = email[:35] + "..." if len(email) > 35 else email
            print(f"Last: {display} -> {user} @ {domain}")
        print("-" * 60)
        print("1. Slice Single Email")
        print("2. Validate Email Format")
        print("3. Extract Domain Info: TLD, Provider")
        print("4. Batch Slice: Multiple emails at once")
        print("5. File Slicer: Extract emails from.txt file")
        print("6. Domain Stats: Most common domains from history")
        print("7. Username Analysis: Patterns and length")
        print("8. Mask Email: For privacy like j***@gmail.com")
        print("9. Generate Sample Emails")
        print("10. View History")
        print("11. Clear History")
        print("12. Quit")
        print("="*60)

    def get_email_input(self, prompt="Enter email: "):
        """Get email from user"""
        return input(prompt).strip()

    # ---------------- Core Validation Logic ----------------
    def is_valid_email(self, email):
        """Check if email matches basic pattern"""
        # Basic regex: something@something.something
        # Not perfect RFC 5322 but good for most cases
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None

    def slice_email(self, email):
        """Split email into username and domain"""
        email = email.strip()
        if not email:
            return None, None, "Empty email"

        if '@' not in email:
            return None, None, "No @ symbol found"

        if email.count('@') > 1:
            return None, None, "Multiple @ symbols found"

        username, domain = email.split('@', 1)

        if not username:
            return None, None, "Username part is empty"
        if not domain:
            return None, None, "Domain part is empty"
        if '.' not in domain:
            return None, None, "Domain missing TLD like.com"

        return username, domain, "Valid"

    def get_tld(self, domain):
        """Extract top level domain"""
        parts = domain.split('.')
        return parts[-1] if parts else ""

    def get_domain_provider(self, domain):
        """Identify common provider or return 'Custom'"""
        domain = domain.lower()
        return self.common_domains.get(domain, "Custom/Company Domain")

    def mask_email(self, email):
        """Mask for privacy: john.doe@gmail.com -> j***.***@gmail.com"""
        username, domain, status = self.slice_email(email)
        if status!= "Valid":
            return email

        # Mask username: first char + *** + last char if long enough
        if len(username) <= 2:
            masked_user = username[0] + "***"
        else:
            masked_user = username[0] + "***" + username[-1]

        return f"{masked_user}@{domain}"

    # ---------------- Feature 1: Single Slice ----------------
    def slice_single(self):
        """Slice one email and show details"""
        print("\n--- Slice Single Email ---")
        email = self.get_email_input()
        if not email:
            print("No email entered.")
            return

        username, domain, status = self.slice_email(email)
        is_valid = self.is_valid_email(email)
        tld = self.get_tld(domain) if domain else ""
        provider = self.get_domain_provider(domain) if domain else ""

        print("\n" + "-" * 55)
        print(f"Email: {email}")
        print(f"Valid Format: {'Yes' if is_valid else 'No'}")
        if status == "Valid":
            print(f"Username: {username}")
            print(f"Domain: {domain}")
            print(f"TLD:.{tld}")
            print(f"Provider: {provider}")
            print(f"Masked: {self.mask_email(email)}")
            print(f"Username Length: {len(username)} chars")
            print(f"Domain Length: {len(domain)} chars")
        else:
            print(f"Error: {status}")
        print("-" * 55)

        self.add_to_history({
            "mode": "Single",
            "email": email,
            "username": username,
            "domain": domain,
            "tld": tld,
            "provider": provider,
            "valid": is_valid,
            "status": status
        })

    # ---------------- Feature 2: Validate ----------------
    def validate_email(self):
        """Check if email is valid format with detailed reasons"""
        print("\n--- Email Validation ---")
        email = self.get_email_input()
        if not email:
            print("No email entered.")
            return

        reasons = []
        is_valid = True

        # Check @ count
        at_count = email.count('@')
        if at_count == 0:
            reasons.append("Missing @ symbol")
            is_valid = False
        elif at_count > 1:
            reasons.append("Too many @ symbols")
            is_valid = False

        # Check basic pattern
        if not self.is_valid_email(email):
            reasons.append("Doesn't match pattern user@domain.tld")
            is_valid = False

        # Check parts if we can split
        if at_count == 1:
            username, domain = email.split('@')
            if not username:
                reasons.append("Username part before @ is empty")
                is_valid = False
            if not domain:
                reasons.append("Domain part after @ is empty")
                is_valid = False
            elif '.' not in domain:
                reasons.append("Domain missing dot for TLD")
                is_valid = False
            elif domain.startswith('.') or domain.endswith('.'):
                reasons.append("Domain cannot start or end with dot")
                is_valid = False

            # Check for invalid chars
            if username and re.search(r'[^a-zA-Z0-9._%+-]', username):
                reasons.append("Username has invalid characters")
                is_valid = False

        print("\n" + "-" * 45)
        print(f"Email: {email}")
        print(f"Valid: {'YES' if is_valid else 'NO'}")
        if reasons:
            print("Issues Found:")
            for i, reason in enumerate(reasons, 1):
                print(f" {i}. {reason}")
        else:
            print("No issues found. Email format looks good!")
        print("-" * 45)

    # ---------------- Feature 3: Domain Info ----------------
    def domain_info(self):
        """Extract detailed domain information"""
        print("\n--- Domain Info Extractor ---")
        email = self.get_email_input()
        username, domain, status = self.slice_email(email)

        if status!= "Valid":
            print(f"Cannot extract domain: {status}")
            return

        tld = self.get_tld(domain)
        provider = self.get_domain_provider(domain)
        domain_parts = domain.split('.')
        subdomain = '.'.join(domain_parts[:-2]) if len(domain_parts) > 2 else "None"

        print("\n" + "-" * 50)
        print(f"Full Email: {email}")
        print(f"Domain: {domain}")
        print(f"Subdomain: {subdomain}")
        print(f"Main Domain: {domain_parts[-2] if len(domain_parts) >= 2 else domain}")
        print(f"TLD:.{tld}")
        print(f"Provider Type: {provider}")
        print("-" * 50)

    # ---------------- Feature 4: Batch Slice ----------------
    def batch_slice(self):
        """Process multiple emails at once"""
        print("\n--- Batch Slice ---")
        print("Enter emails one per line. Type 'END' when done.")
        emails = []
        while True:
            line = input()
            if line.strip().upper() == "END":
                break
            if line.strip():
                emails.append(line.strip())

        if not emails:
            print("No emails entered.")
            return

        print(f"\n--- Processing {len(emails)} Emails ---")
        print(f"{'Email':<30} | {'Username':<20} | {'Domain':<20} | {'Valid'}")
        print("-" * 85)

        results = []
        valid_count = 0
        for email in emails:
            username, domain, status = self.slice_email(email)
            is_valid = self.is_valid_email(email)
            if is_valid:
                valid_count += 1

            display_email = email[:28] + ".." if len(email) > 30 else email
            display_user = (username[:18] + ".." if username and len(username) > 20 else username) or "N/A"
            display_domain = (domain[:18] + ".." if domain and len(domain) > 20 else domain) or "N/A"
            valid_str = "Yes" if is_valid else "No"

            print(f"{display_email:<30} | {display_user:<20} | {display_domain:<20} | {valid_str}")
            results.append({
                "email": email,
                "username": username,
                "domain": domain,
                "valid": is_valid
            })

        print("-" * 85)
        print(f"Total: {len(emails)} | Valid: {valid_count} | Invalid: {len(emails) - valid_count}")

        self.add_to_history({
            "mode": "Batch",
            "count": len(emails),
            "valid_count": valid_count,
            "results": results[:10] # save first 10
        })

    # ---------------- Feature 5: File Slicer ----------------
    def file_slicer(self):
        """Extract all emails from a text file"""
        print("\n--- File Slicer ---")
        filepath = input("Enter path to.txt file: ").strip()

        if not os.path.exists(filepath):
            print(f"File not found: {filepath}")
            return

        try:
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                text = f.read()
        except Exception as e:
            print(f"Error reading file: {e}")
            return

        # Find all email patterns in text
        email_pattern = r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b'
        found_emails = re.findall(email_pattern, text)
        # Remove duplicates but keep order
        unique_emails = []
        seen = set()
        for email in found_emails:
            if email.lower() not in seen:
                unique_emails.append(email)
                seen.add(email.lower())

        print(f"\n--- Found {len(unique_emails)} Unique Emails in {os.path.basename(filepath)} ---")
        if not unique_emails:
            print("No valid emails found in file.")
            return

        # Analyze them
        domains = []
        for email in unique_emails[:20]: # show first 20
            username, domain, status = self.slice_email(email)
            if status == "Valid":
                domains.append(domain)
            print(f" {email}")

        if len(unique_emails) > 20:
            print(f"... and {len(unique_emails) - 20} more")

        # Domain stats
        if domains:
            domain_counter = Counter(domains)
            print(f"\nTop Domains:")
            for domain, count in domain_counter.most_common(5):
                print(f" {domain}: {count}")

        self.add_to_history({
            "mode": "File",
            "file": os.path.basename(filepath),
            "emails_found": len(unique_emails),
            "top_domain": domain_counter.most_common(1)[0][0] if domains else None
        })

    # ---------------- Feature 6: Domain Stats ----------------
    def domain_stats(self):
        """Stats from history"""
        if not self.history:
            print("\nNo history yet. Slice some emails first!")
            return

        # Collect all valid domains from history
        domains = []
        tlds = []
        providers = []

        for entry in self.history:
            if entry.get('valid') and entry.get('domain'):
                domains.append(entry['domain'].lower())
                tld = entry.get('tld', '')
                if tld:
                    tlds.append(tld.lower())
                provider = entry.get('provider', '')
                if provider and provider!= "Custom/Company Domain":
                    providers.append(provider)

        if not domains:
            print("\nNo valid domains in history.")
            return

        domain_counter = Counter(domains)
        tld_counter = Counter(tlds)
        provider_counter = Counter(providers)

        print("\n--- Domain Stats from History ---")
        print(f"Total Emails Analyzed: {len(self.history)}")
        print(f"Unique Domains: {len(set(domains))}")
        print(f"\nTop 10 Domains:")
        for domain, count in domain_counter.most_common(10):
            percent = (count / len(domains)) * 100
            print(f" {domain:<30} {count:>4} ({percent:>5.1f}%)")

        print(f"\nTop TLDs:")
        for tld, count in tld_counter.most_common(5):
            print(f".{tld:<10} {count:>4}")

        if provider_counter:
            print(f"\nTop Providers:")
            for provider, count in provider_counter.most_common(5):
                print(f" {provider:<30} {count:>4}")
        print("-" * 40)

    # ---------------- Feature 7: Username Analysis ----------------
    def username_analysis(self):
        """Analyze username patterns"""
        if not self.history:
            print("\nNo history yet. Slice some emails first!")
            return

        usernames = [h.get('username', '') for h in self.history if h.get('valid') and h.get('username')]
        if not usernames:
            print("\nNo valid usernames in history.")
            return

        lengths = [len(u) for u in usernames]
        avg_len = sum(lengths) / len(lengths)

        # Check patterns
        has_numbers = sum(1 for u in usernames if re.search(r'\d', u))
        has_dots = sum(1 for u in usernames if '.' in u)
        has_underscore = sum(1 for u in usernames if '_' in u)
        has_plus = sum(1 for u in usernames if '+' in u)

        # First letter frequency
        first_letters = Counter(u[0].lower() for u in usernames if u)

        print("\n--- Username Analysis ---")
        print(f"Total Usernames Analyzed: {len(usernames)}")
        print(f"Average Length: {avg_len:.1f} characters")
        print(f"Shortest: {min(lengths)} chars | Longest: {max(lengths)} chars")
        print(f"\nPatterns:")
        print(f" Contains Numbers: {has_numbers} ({has_numbers/len(usernames)*100:.1f}%)")
        print(f" Contains Dots: {has_dots} ({has_dots/len(usernames)*100:.1f}%)")
        print(f" Contains Underscore: {has_underscore} ({has_underscore/len(usernames)*100:.1f}%)")
        print(f" Contains Plus: {has_plus} ({has_plus/len(usernames)*100:.1f}%)")
        print(f"\nMost Common First Letters:")
        for letter, count in first_letters.most_common(5):
            print(f" {letter}: {count}")
        print("-" * 40)

    # ---------------- Feature 8: Mask Email ----------------
    def mask_email_feature(self):
        """Mask emails for privacy"""
        print("\n--- Email Masker ---")
        print("1. Mask single email")
        print("2. Mask all emails in history")
        choice = input("Pick 1 or 2: ").strip()

        if choice == "1":
            email = self.get_email_input()
            masked = self.mask_email(email)
            print(f"\nOriginal: {email}")
            print(f"Masked: {masked}")
        elif choice == "2":
            if not self.history:
                print("No history to mask.")
                return
            print("\n--- Masked History ---")
            for entry in self.history[-20:]:
                if entry.get('valid') and entry.get('email'):
                    masked = self.mask_email(entry['email'])
                    print(f" {masked}")
            print("-" * 30)
        else:
            print("Invalid choice.")

    # ---------------- Feature 9: Generate Samples ----------------
    def generate_samples(self):
        """Generate sample emails for testing"""
        print("\n--- Sample Email Generator ---")
        count = self.get_int("How many samples? 1-20: ")
        count = max(1, min(20, count))

        first_names = ["john", "jane", "alex", "sam", "chris", "pat", "taylor", "jordan"]
        last_names = ["smith", "doe", "johnson", "lee", "brown", "davis", "wilson", "clark"]
        domains = list(self.common_domains.keys())[:5]

        print(f"\nGenerated {count} Sample Emails:")
        print("-" * 50)
        samples = []
        for i in range(count):
            fname = random.choice(first_names)
            lname = random.choice(last_names)
            domain = random.choice(domains)

            # Random format
            format_type = random.choice(['dot', 'underscore', 'number', 'plain'])
            if format_type == 'dot':
                username = f"{fname}.{lname}"
            elif format_type == 'underscore':
                username = f"{fname}_{lname}"
            elif format_type == 'number':
                username = f"{fname}{random.randint(1, 99)}"
            else:
                username = fname + lname

            email = f"{username}@{domain}"
            samples.append(email)
            print(f"{i+1}. {email}")

        print("-" * 50)
        print("Note: These are fake emails for testing only")

    # ---------------- History ----------------
    def view_history(self):
        """Show recent slices"""
        if not self.history:
            print("\nNo history yet.")
            return

        print("\n--- History: Last 20 ---")
        for i, entry in enumerate(self.history[-20:], 1):
            mode = entry.get('mode', 'Unknown')
            email = entry.get('email', 'N/A')
            valid = entry.get('valid', False)
            display = email[:35] + "..." if len(email) > 35 else email
            status = "Valid" if valid else "Invalid"
            print(f"{i}. [{entry['timestamp']}] {mode} | {display} | {status}")
        print("-" * 40)

    def clear_history(self):
        """Delete all history"""
        confirm = input("Delete all history? y/n: ").lower()
        if confirm == 'y':
            self.history = []
            if os.path.exists(HISTORY_FILE):
                os.remove(HISTORY_FILE)
            print("History cleared.")
        else:
            print("Cancelled.")

    def run(self):
        """Main program loop"""
        print("Welcome to Email Slicer Deluxe!")
        print("Split emails, validate format, extract domains, analyze stats.")
        print("Example: john.doe@gmail.com -> john.doe @ gmail.com")

        while True:
            self.display_menu()
            choice = input("Choose 1-12: ").strip()

            if choice == "1":
                self.slice_single()
            elif choice == "2":
                self.validate_email()
            elif choice == "3":
                self.domain_info()
            elif choice == "4":
                self.batch_slice()
            elif choice == "5":
                self.file_slicer()
            elif choice == "6":
                self.domain_stats()
            elif choice == "7":
                self.username_analysis()
            elif choice == "8":
                self.mask_email_feature()
            elif choice == "9":
                self.generate_samples()
            elif choice == "10":
                self.view_history()
            elif choice == "11":
                self.clear_history()
            elif choice == "12":
                print("\nDon't forget the @ symbol! Goodbye!")
                break
            else:
                print("Please pick 1-12.")

            input("\nPress Enter to continue...")

if __name__ == "__main__":
    slicer = EmailSlicer()
    slicer.run()