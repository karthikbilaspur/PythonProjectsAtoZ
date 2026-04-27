import json
import os
import re
from datetime import datetime
from collections import Counter

CONTACTS_FILE = "contacts.json"

class ContactBook:
    """Full featured contact book with groups, search, and import/export"""

    def __init__(self):
        self.contacts = self.load_contacts()
        self.next_id = self.get_next_id()

    def load_contacts(self):
        """Load contacts from JSON file"""
        if os.path.exists(CONTACTS_FILE):
            try:
                with open(CONTACTS_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except json.JSONDecodeError:
                print("Warning: Could not read contacts.json, starting fresh")
                return []
        return []

    def save_contacts(self):
        """Save contacts to JSON"""
        with open(CONTACTS_FILE, "w", encoding="utf-8") as f:
            json.dump(self.contacts, f, indent=2, ensure_ascii=False)

    def get_next_id(self):
        """Get next available ID"""
        if not self.contacts:
            return 1
        return max(contact['id'] for contact in self.contacts) + 1

    def display_menu(self):
        """Main menu"""
        total = len(self.contacts)
        favorites = sum(1 for c in self.contacts if c.get('favorite', False))

        print("\n" + "="*60)
        print(" CONTACT BOOK")
        print("="*60)
        print(f"Total Contacts: {total} | Favorites: {favorites}")
        print("-" * 60)
        print("1. Add Contact")
        print("2. View All Contacts")
        print("3. Search Contacts")
        print("4. View Contact Details")
        print("5. Edit Contact")
        print("6. Delete Contact")
        print("7. Toggle Favorite")
        print("8. Filter by Group")
        print("9. List Favorites")
        print("10. Import from CSV")
        print("11. Export to CSV")
        print("12. Export to.txt")
        print("13. Contact Stats")
        print("14. Quit")
        print("="*60)

    def get_input(self, prompt, allow_empty=False):
        """Get user input with validation"""
        while True:
            value = input(prompt).strip()
            if value or allow_empty:
                return value
            print("Input cannot be empty.")

    def validate_phone(self, phone):
        """Basic phone validation: digits, spaces, dashes, parentheses, +"""
        if not phone:
            return True # Optional field
        # Remove common formatting to count digits
        digits_only = re.sub(r'[\s\-\(\)\+]', '', phone)
        if not digits_only.isdigit():
            return False
        if len(digits_only) < 7 or len(digits_only) > 15:
            return False
        return True

    def validate_email(self, email):
        """Basic email validation"""
        if not email:
            return True # Optional field
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None

    def format_phone(self, phone):
        """Format phone number for display"""
        digits = re.sub(r'\D', '', phone)
        if len(digits) == 10: # US format
            return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
        elif len(digits) == 11 and digits[0] == '1': # US with country code
            return f"+1 ({digits[1:4]}) {digits[4:7]}-{digits[7:]}"
        return phone # Return as-is if unknown format

    # ---------------- Feature 1: Add Contact ----------------
    def add_contact(self):
        """Add new contact with all fields"""
        print("\n--- Add New Contact ---")
        name = self.get_input("Name: ")
        if not name:
            print("Cancelled.")
            return

        # Check for duplicate name
        if any(c['name'].lower() == name.lower() for c in self.contacts):
            confirm = input(f"Contact '{name}' already exists. Add anyway? y/n: ").lower()
            if confirm!= 'y':
                print("Cancelled.")
                return

        phone = self.get_input("Phone (optional): ", allow_empty=True)
        while phone and not self.validate_phone(phone):
            print("Invalid phone. Use digits, spaces, dashes, parentheses, +")
            phone = self.get_input("Phone (optional): ", allow_empty=True)

        email = self.get_input("Email (optional): ", allow_empty=True)
        while email and not self.validate_email(email):
            print("Invalid email format.")
            email = self.get_input("Email (optional): ", allow_empty=True)

        address = self.get_input("Address (optional): ", allow_empty=True)
        group = self.get_input("Group e.g. Family/Work/Friends (optional): ", allow_empty=True)
        notes = self.get_input("Notes (optional): ", allow_empty=True)

        contact = {
            "id": self.next_id,
            "name": name,
            "phone": phone,
            "email": email,
            "address": address,
            "group": group if group else "None",
            "notes": notes,
            "favorite": False,
            "created": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        self.contacts.append(contact)
        self.next_id += 1
        self.save_contacts()

        print(f"\nAdded: [{contact['id']}] {name}")
        if phone:
            print(f"Phone: {self.format_phone(phone)}")
        if email:
            print(f"Email: {email}")

    # ---------------- Feature 2: View All ----------------
    def format_contact_line(self, contact, show_details=False):
        """Format contact for list display"""
        fav = "★" if contact.get('favorite') else " "
        phone = self.format_phone(contact['phone']) if contact['phone'] else "No phone"
        group = f"[{contact['group']}]" if contact['group']!= "None" else ""

        line = f"[{contact['id']:3}] {fav} {contact['name']:<25} {phone:<20} {group}"

        if show_details:
            details = []
            if contact['email']:
                details.append(f"Email: {contact['email']}")
            if contact['address']:
                details.append(f"Addr: {contact['address'][:40]}")
            if contact['notes']:
                details.append(f"Note: {contact['notes'][:40]}")
            if details:
                line += "\n " + " | ".join(details)

        return line

    def view_all_contacts(self):
        """Display all contacts sorted by name"""
        if not self.contacts:
            print("\nNo contacts yet. Add some first!")
            return

        # Sort by name case-insensitive
        sorted_contacts = sorted(self.contacts, key=lambda x: x['name'].lower())

        print(f"\n--- All Contacts ({len(sorted_contacts)}) ---")
        print("-" * 75)
        for contact in sorted_contacts:
            print(self.format_contact_line(contact))
        print("-" * 75)

    # ---------------- Feature 3: Search ----------------
    def search_contacts(self):
        """Search by name, phone, email, or group"""
        print("\n--- Search Contacts ---")
        keyword = self.get_input("Search keyword: ").lower()
        if not keyword:
            return

        results = []
        for contact in self.contacts:
            # Search in multiple fields
            searchable = " ".join([
                contact['name'],
                contact['phone'],
                contact['email'],
                contact['address'],
                contact['group'],
                contact['notes']
            ]).lower()

            if keyword in searchable:
                results.append(contact)

        if not results:
            print(f"No contacts found matching '{keyword}'")
            return

        print(f"\n--- Found {len(results)} Results ---")
        print("-" * 75)
        for contact in results:
            print(self.format_contact_line(contact, show_details=True))
        print("-" * 75)

    # ---------------- Feature 4: View Details ----------------
    def find_contact_by_id(self, contact_id):
        """Find contact by ID"""
        for contact in self.contacts:
            if contact['id'] == contact_id:
                return contact
        return None

    def view_contact_details(self):
        """Show full details of one contact"""
        print("\n--- View Contact Details ---")
        contact_id = self.get_int("Enter contact ID: ")
        contact = self.find_contact_by_id(contact_id)

        if not contact:
            print(f"Contact {contact_id} not found.")
            return

        print("\n" + "="*50)
        print(f" CONTACT DETAILS")
        print("="*50)
        print(f"ID: {contact['id']}")
        print(f"Name: {contact['name']} {'★ Favorite' if contact.get('favorite') else ''}")
        print(f"Phone: {self.format_phone(contact['phone']) if contact['phone'] else 'N/A'}")
        print(f"Email: {contact['email'] or 'N/A'}")
        print(f"Address: {contact['address'] or 'N/A'}")
        print(f"Group: {contact['group']}")
        print(f"Notes: {contact['notes'] or 'N/A'}")
        print(f"Created: {contact['created']}")
        print(f"Updated: {contact['updated']}")
        print("="*50)

    # ---------------- Features 5-7: Edit/Delete/Favorite ----------------
    def edit_contact(self):
        """Edit existing contact"""
        print("\n--- Edit Contact ---")
        contact_id = self.get_int("Enter contact ID to edit: ")
        contact = self.find_contact_by_id(contact_id)

        if not contact:
            print(f"Contact {contact_id} not found.")
            return

        print(f"\nEditing: {contact['name']}")
        print("Press Enter to keep current value")

        new_name = input(f"Name [{contact['name']}]: ").strip()
        if new_name:
            contact['name'] = new_name

        new_phone = input(f"Phone [{contact['phone']}]: ").strip()
        if new_phone:
            while not self.validate_phone(new_phone):
                print("Invalid phone format.")
                new_phone = input(f"Phone [{contact['phone']}]: ").strip()
                if not new_phone:
                    break
            if new_phone:
                contact['phone'] = new_phone

        new_email = input(f"Email [{contact['email']}]: ").strip()
        if new_email:
            while not self.validate_email(new_email):
                print("Invalid email format.")
                new_email = input(f"Email [{contact['email']}]: ").strip()
                if not new_email:
                    break
            if new_email:
                contact['email'] = new_email

        new_address = input(f"Address [{contact['address']}]: ").strip()
        if new_address:
            contact['address'] = new_address

        new_group = input(f"Group [{contact['group']}]: ").strip()
        if new_group:
            contact['group'] = new_group

        new_notes = input(f"Notes [{contact['notes']}]: ").strip()
        if new_notes:
            contact['notes'] = new_notes

        contact['updated'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.save_contacts()
        print("Updated.")

    def delete_contact(self):
        """Delete contact"""
        print("\n--- Delete Contact ---")
        contact_id = self.get_int("Enter contact ID to delete: ")
        contact = self.find_contact_by_id(contact_id)

        if not contact:
            print(f"Contact {contact_id} not found.")
            return

        confirm = input(f"Delete '{contact['name']}'? y/n: ").lower()
        if confirm == 'y':
            self.contacts.remove(contact)
            self.save_contacts()
            print("Deleted.")
        else:
            print("Cancelled.")

    def toggle_favorite(self):
        """Toggle favorite status"""
        print("\n--- Toggle Favorite ---")
        contact_id = self.get_int("Enter contact ID: ")
        contact = self.find_contact_by_id(contact_id)

        if not contact:
            print(f"Contact {contact_id} not found.")
            return

        contact['favorite'] = not contact.get('favorite', False)
        contact['updated'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.save_contacts()

        status = "added to" if contact['favorite'] else "removed from"
        print(f"{contact['name']} {status} favorites.")

    # ---------------- Features 8-9: Filter Favorites ----------------
    def filter_by_group(self):
        """Show contacts by group"""
        if not self.contacts:
            print("\nNo contacts yet.")
            return

        # Get all unique groups
        groups = sorted(set(c['group'] for c in self.contacts if c['group']!= "None"))
        if not groups:
            print("\nNo groups found. Add group to contacts first.")
            return

        print("\n--- Filter by Group ---")
        for i, group in enumerate(groups, 1):
            count = sum(1 for c in self.contacts if c['group'] == group)
            print(f"{i}. {group} ({count})")

        choice = self.get_int(f"Pick 1-{len(groups)}: ", 1, len(groups))
        selected_group = groups[choice - 1]

        filtered = [c for c in self.contacts if c['group'] == selected_group]
        print(f"\n--- Group: {selected_group} ({len(filtered)}) ---")
        print("-" * 75)
        for contact in filtered:
            print(self.format_contact_line(contact))
        print("-" * 75)

    def list_favorites(self):
        """Show only favorite contacts"""
        favorites = [c for c in self.contacts if c.get('favorite', False)]

        if not favorites:
            print("\nNo favorites yet. Mark some contacts as favorite!")
            return

        print(f"\n--- Favorite Contacts ({len(favorites)}) ---")
        print("-" * 75)
        for contact in sorted(favorites, key=lambda x: x['name'].lower()):
            print(self.format_contact_line(contact, show_details=True))
        print("-" * 75)

    # ---------------- Features 10-12: Import/Export ----------------
    def import_csv(self):
        """Import contacts from CSV file"""
        print("\n--- Import from CSV ---")
        print("Expected format: Name,Phone,Email,Address,Group,Notes")
        filepath = self.get_input("Enter path to.csv file: ")

        if not os.path.exists(filepath):
            print(f"File not found: {filepath}")
            return

        imported = 0
        skipped = 0

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                lines = f.readlines()

            # Skip header if present
            start_idx = 1 if lines and 'name' in lines[0].lower() else 0

            for line_num, line in enumerate(lines[start_idx:], start_idx + 1):
                parts = [p.strip().strip('"') for p in line.split(',')]
                if len(parts) < 1 or not parts[0]:
                    skipped += 1
                    continue

                name = parts[0]
                phone = parts[1] if len(parts) > 1 else ""
                email = parts[2] if len(parts) > 2 else ""
                address = parts[3] if len(parts) > 3 else ""
                group = parts[4] if len(parts) > 4 else "None"
                notes = parts[5] if len(parts) > 5 else ""

                # Basic validation
                if phone and not self.validate_phone(phone):
                    print(f"Line {line_num}: Invalid phone, skipping")
                    skipped += 1
                    continue
                if email and not self.validate_email(email):
                    print(f"Line {line_num}: Invalid email, skipping")
                    skipped += 1
                    continue

                contact = {
                    "id": self.next_id,
                    "name": name,
                    "phone": phone,
                    "email": email,
                    "address": address,
                    "group": group if group else "None",
                    "notes": notes,
                    "favorite": False,
                    "created": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }

                self.contacts.append(contact)
                self.next_id += 1
                imported += 1

            self.save_contacts()
            print(f"\nImport complete: {imported} imported, {skipped} skipped")

        except Exception as e:
            print(f"Error importing: {e}")

    def export_csv(self):
        """Export contacts to CSV"""
        if not self.contacts:
            print("\nNo contacts to export.")
            return

        filename = f"contacts_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write("Name,Phone,Email,Address,Group,Notes,Favorite\n")
                for c in self.contacts:
                    # Escape commas in fields
                    fields = [
                        c['name'],
                        c['phone'],
                        c['email'],
                        c['address'].replace(',', ';'),
                        c['group'],
                        c['notes'].replace(',', ';'),
                        str(c.get('favorite', False))
                    ]
                    # Quote fields that contain commas
                    quoted = [f'"{f}"' if ',' in f else f for f in fields]
                    f.write(','.join(quoted) + '\n')

            print(f"\nExported {len(self.contacts)} contacts to: {filename}")
        except Exception as e:
            print(f"Error exporting: {e}")

    def export_txt(self):
        """Export to readable text file"""
        if not self.contacts:
            print("\nNo contacts to export.")
            return

        filename = f"contacts_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"

        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write("CONTACT BOOK EXPORT\n")
                f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Total Contacts: {len(self.contacts)}\n")
                f.write("="*60 + "\n\n")

                for contact in sorted(self.contacts, key=lambda x: x['name'].lower()):
                    f.write(f"Name: {contact['name']}")
                    if contact.get('favorite'):
                        f.write(" ★")
                    f.write("\n")
                    if contact['phone']:
                        f.write(f"Phone: {self.format_phone(contact['phone'])}\n")
                    if contact['email']:
                        f.write(f"Email: {contact['email']}\n")
                    if contact['address']:
                        f.write(f"Address: {contact['address']}\n")
                    if contact['group']!= "None":
                        f.write(f"Group: {contact['group']}\n")
                    if contact['notes']:
                        f.write(f"Notes: {contact['notes']}\n")
                    f.write("\n")

            print(f"\nExported to: {filename}")
        except Exception as e:
            print(f"Error exporting: {e}")

    # ---------------- Feature 13: Stats ----------------
    def show_stats(self):
        """Show statistics"""
        if not self.contacts:
            print("\nNo contacts yet.")
            return

        total = len(self.contacts)
        with_phone = sum(1 for c in self.contacts if c['phone'])
        with_email = sum(1 for c in self.contacts if c['email'])
        with_address = sum(1 for c in self.contacts if c['address'])
        favorites = sum(1 for c in self.contacts if c.get('favorite'))

        # Group stats
        group_counter = Counter(c['group'] for c in self.contacts if c['group']!= "None")

        # Domain stats from emails
        domains = []
        for c in self.contacts:
            if c['email'] and '@' in c['email']:
                domain = c['email'].split('@')[1].lower()
                domains.append(domain)
        domain_counter = Counter(domains)

        print("\n" + "="*50)
        print(" CONTACT STATS")
        print("="*50)
        print(f"Total Contacts: {total}")
        print(f"Favorites: {favorites}")
        print(f"\nCompleteness:")
        print(f" With Phone: {with_phone} ({with_phone/total*100:.1f}%)")
        print(f" With Email: {with_email} ({with_email/total*100:.1f}%)")
        print(f" With Address: {with_address} ({with_address/total*100:.1f}%)")

        if group_counter:
            print(f"\nTop Groups:")
            for group, count in group_counter.most_common(5):
                print(f" {group}: {count}")

        if domain_counter:
            print(f"\nTop Email Domains:")
            for domain, count in domain_counter.most_common(5):
                print(f" {domain}: {count}")

        print("="*50)

    def get_int(self, prompt):
        """Helper for getting integer input"""
        while True:
            try:
                return int(input(prompt).strip())
            except ValueError:
                print("Invalid number.")

    def run(self):
        """Main program loop"""
        print("Welcome to Contact Book!")
        print("Store names, numbers, emails. Search, group, and export.")

        while True:
            self.display_menu()
            choice = input("Choose 1-14: ").strip()

            if choice == "1":
                self.add_contact()
            elif choice == "2":
                self.view_all_contacts()
            elif choice == "3":
                self.search_contacts()
            elif choice == "4":
                self.view_contact_details()
            elif choice == "5":
                self.edit_contact()
            elif choice == "6":
                self.delete_contact()
            elif choice == "7":
                self.toggle_favorite()
            elif choice == "8":
                self.filter_by_group()
            elif choice == "9":
                self.list_favorites()
            elif choice == "10":
                self.import_csv()
            elif choice == "11":
                self.export_csv()
            elif choice == "12":
                self.export_txt()
            elif choice == "13":
                self.show_stats()
            elif choice == "14":
                print("\nContacts saved to contacts.json. Goodbye!")
                break
            else:
                print("Please pick 1-14.")

            input("\nPress Enter to continue...")

if __name__ == "__main__":
    app = ContactBook()
    app.run()