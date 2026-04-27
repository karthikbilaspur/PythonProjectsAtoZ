import json
import os
from datetime import datetime
from collections import Counter

NOTES_FILE = "notes.json"

class NoteApp:
    """Full featured Note Taking CLI with tags, search, pin, and export"""

    def __init__(self):
        self.notes = self.load_notes()
        self.next_id = self.get_next_id()

    def load_notes(self):
        """Load notes from JSON file"""
        if os.path.exists(NOTES_FILE):
            try:
                with open(NOTES_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except json.JSONDecodeError:
                print("Warning: Could not read notes.json, starting fresh")
                return []
        return []

    def save_notes(self):
        """Save notes to JSON"""
        with open(NOTES_FILE, "w", encoding="utf-8") as f:
            json.dump(self.notes, f, indent=2, ensure_ascii=False)

    def get_next_id(self):
        """Get next available ID"""
        if not self.notes:
            return 1
        return max(note['id'] for note in self.notes) + 1

    def display_menu(self):
        """Main menu"""
        total = len(self.notes)
        pinned = sum(1 for n in self.notes if n.get('pinned', False))

        print("\n" + "="*60)
        print(" NOTE TAKING APP")
        print("="*60)
        print(f"Total Notes: {total} | Pinned: {pinned}")
        print("-" * 60)
        print("1. Create Note")
        print("2. View All Notes")
        print("3. View Pinned Notes")
        print("4. Read Note: Full content")
        print("5. Search Notes")
        print("6. Filter by Tag")
        print("7. Edit Note")
        print("8. Delete Note")
        print("9. Pin/Unpin Note")
        print("10. Add/Remove Tags")
        print("11. Export Note to.txt")
        print("12. Export All to Markdown")
        print("13. Stats & Tag Cloud")
        print("14. Clear All Notes")
        print("15. Quit")
        print("="*60)

    def get_input(self, prompt, allow_empty=False):
        """Get user input with validation"""
        while True:
            value = input(prompt).strip()
            if value or allow_empty:
                return value
            print("Input cannot be empty.")

    def get_multiline_input(self, prompt="Enter note content: "):
        """Get multi-line text input"""
        print(prompt + " (Type 'END' on new line when done)")
        lines = []
        while True:
            line = input()
            if line.strip().upper() == "END":
                break
            lines.append(line)
        return "\n".join(lines)

    def get_int(self, prompt):
        """Get integer input"""
        while True:
            try:
                return int(input(prompt).strip())
            except ValueError:
                print("Invalid number.")

    # ---------------- Feature 1: Create Note ----------------
    def create_note(self):
        """Create new note with title, content, tags"""
        print("\n--- Create New Note ---")
        title = self.get_input("Title: ")
        if not title:
            print("Cancelled.")
            return

        content = self.get_multiline_input("Content: ")
        if not content:
            print("Note must have content. Cancelled.")
            return

        tags_input = self.get_input("Tags comma separated (optional): ", allow_empty=True)
        tags = [t.strip() for t in tags_input.split(',') if t.strip()] if tags_input else []

        note = {
            "id": self.next_id,
            "title": title,
            "content": content,
            "tags": tags,
            "pinned": False,
            "created": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "word_count": len(content.split()),
            "char_count": len(content)
        }

        self.notes.append(note)
        self.next_id += 1
        self.save_notes()

        print(f"\nCreated: [{note['id']}] {title}")
        print(f"Words: {note['word_count']} | Chars: {note['char_count']}")
        if tags:
            print(f"Tags: {', '.join(tags)}")

    # ---------------- Feature 2: View All ----------------
    def format_note_line(self, note):
        """Format note for list display"""
        pin = "★" if note.get('pinned') else " "
        tags = f"#{' #'.join(note['tags'])}" if note['tags'] else ""
        preview = note['content'][:50].replace('\n', ' ')
        if len(note['content']) > 50:
            preview += "..."

        return (f"[{note['id']:3}] {pin} {note['title'][:30]:<30} | "
                f"{note['updated'][:10]} | {note['word_count']:>4}w {tags}")

    def view_all_notes(self):
        """Display all notes, pinned first"""
        if not self.notes:
            print("\nNo notes yet. Create some first!")
            return

        # Sort: pinned first, then by updated date desc
        sorted_notes = sorted(
            self.notes,
            key=lambda x: (not x.get('pinned', False), x['updated']),
            reverse=True
        )

        print(f"\n--- All Notes ({len(sorted_notes)}) ---")
        print("-" * 80)
        for note in sorted_notes:
            print(self.format_note_line(note))
        print("-" * 80)

    # ---------------- Feature 3: View Pinned ----------------
    def view_pinned_notes(self):
        """Show only pinned notes"""
        pinned = [n for n in self.notes if n.get('pinned', False)]

        if not pinned:
            print("\nNo pinned notes. Pin some with option 9!")
            return

        print(f"\n--- Pinned Notes ({len(pinned)}) ---")
        print("-" * 80)
        for note in sorted(pinned, key=lambda x: x['updated'], reverse=True):
            print(self.format_note_line(note))
        print("-" * 80)

    # ---------------- Feature 4: Read Note ----------------
    def find_note_by_id(self, note_id):
        """Find note by ID"""
        for note in self.notes:
            if note['id'] == note_id:
                return note
        return None

    def read_note(self):
        """Display full content of one note"""
        print("\n--- Read Note ---")
        note_id = self.get_int("Enter note ID: ")
        note = self.find_note_by_id(note_id)

        if not note:
            print(f"Note {note_id} not found.")
            return

        print("\n" + "="*60)
        print(f" {note['title']}")
        print("="*60)
        if note.get('pinned'):
            print("★ PINNED")
        print(f"ID: {note['id']} | Words: {note['word_count']} | Chars: {note['char_count']}")
        print(f"Created: {note['created']} | Updated: {note['updated']}")
        if note['tags']:
            print(f"Tags: #{' #'.join(note['tags'])}")
        print("-" * 60)
        print(note['content'])
        print("="*60)

    # ---------------- Feature 5-6: Search/Filter ----------------
    def search_notes(self):
        """Search title, content, and tags"""
        print("\n--- Search Notes ---")
        keyword = self.get_input("Search keyword: ").lower()
        if not keyword:
            return

        results = []
        for note in self.notes:
            searchable = " ".join([
                note['title'],
                note['content'],
                " ".join(note['tags'])
            ]).lower()

            if keyword in searchable:
                results.append(note)

        if not results:
            print(f"No notes found matching '{keyword}'")
            return

        print(f"\n--- Found {len(results)} Results ---")
        print("-" * 80)
        for note in sorted(results, key=lambda x: x['updated'], reverse=True):
            print(self.format_note_line(note))
        print("-" * 80)

    def filter_by_tag(self):
        """Show notes with specific tag"""
        if not self.notes:
            print("\nNo notes yet.")
            return

        # Get all unique tags
        all_tags = set()
        for note in self.notes:
            all_tags.update(note['tags'])

        if not all_tags:
            print("\nNo tags found. Add tags to notes first with option 10.")
            return

        print("\n--- Filter by Tag ---")
        tag_list = sorted(list(all_tags))
        for i, tag in enumerate(tag_list, 1):
            count = sum(1 for n in self.notes if tag in n['tags'])
            print(f"{i}. #{tag} ({count})")

        choice = self.get_int(f"Pick 1-{len(tag_list)}: ", 1, len(tag_list))
        selected_tag = tag_list[choice - 1]

        filtered = [n for n in self.notes if selected_tag in n['tags']]
        print(f"\n--- Tag: #{selected_tag} ({len(filtered)}) ---")
        print("-" * 80)
        for note in sorted(filtered, key=lambda x: x['updated'], reverse=True):
            print(self.format_note_line(note))
        print("-" * 80)

    # ---------------- Features 7-9: Edit/Delete/Pin ----------------
    def edit_note(self):
        """Edit existing note"""
        print("\n--- Edit Note ---")
        note_id = self.get_int("Enter note ID to edit: ")
        note = self.find_note_by_id(note_id)

        if not note:
            print(f"Note {note_id} not found.")
            return

        print(f"\nEditing: {note['title']}")
        print("Press Enter to keep current value")

        new_title = input(f"Title [{note['title']}]: ").strip()
        if new_title:
            note['title'] = new_title

        print(f"\nCurrent content ({note['word_count']} words):")
        print("-" * 40)
        print(note['content'][:200] + ("..." if len(note['content']) > 200 else ""))
        print("-" * 40)

        edit_content = input("Edit content? y/n: ").lower()
        if edit_content == 'y':
            print("Enter new content:")
            note['content'] = self.get_multiline_input("")
            note['word_count'] = len(note['content'].split())
            note['char_count'] = len(note['content'])

        note['updated'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.save_notes()
        print("Updated.")

    def delete_note(self):
        """Delete note"""
        print("\n--- Delete Note ---")
        note_id = self.get_int("Enter note ID to delete: ")
        note = self.find_note_by_id(note_id)

        if not note:
            print(f"Note {note_id} not found.")
            return

        print(f"Delete: '{note['title']}'?")
        print(f"Preview: {note['content'][:100]}...")
        confirm = input("y/n: ").lower()
        if confirm == 'y':
            self.notes.remove(note)
            self.save_notes()
            print("Deleted.")
        else:
            print("Cancelled.")

    def toggle_pin(self):
        """Pin or unpin note"""
        print("\n--- Pin/Unpin Note ---")
        note_id = self.get_int("Enter note ID: ")
        note = self.find_note_by_id(note_id)

        if not note:
            print(f"Note {note_id} not found.")
            return

        note['pinned'] = not note.get('pinned', False)
        note['updated'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.save_notes()

        status = "pinned" if note['pinned'] else "unpinned"
        print(f"{note['title']} {status}.")

    # ---------------- Feature 10: Tags ----------------
    def manage_tags(self):
        """Add or remove tags from note"""
        print("\n--- Manage Tags ---")
        note_id = self.get_int("Enter note ID: ")
        note = self.find_note_by_id(note_id)

        if not note:
            print(f"Note {note_id} not found.")
            return

        print(f"\nNote: {note['title']}")
        print(f"Current tags: {', '.join(note['tags']) if note['tags'] else 'None'}")
        print("\n1. Add tags 2. Remove tags 3. Clear all tags")
        choice = input("Pick 1-3: ").strip()

        if choice == "1":
            new_tags = self.get_input("Tags to add, comma separated: ")
            tags_to_add = [t.strip() for t in new_tags.split(',') if t.strip()]
            for tag in tags_to_add:
                if tag not in note['tags']:
                    note['tags'].append(tag)
            print(f"Added tags. Now: {', '.join(note['tags'])}")

        elif choice == "2":
            if not note['tags']:
                print("No tags to remove.")
                return
            for i, tag in enumerate(note['tags'], 1):
                print(f"{i}. {tag}")
            idx = self.get_int(f"Pick 1-{len(note['tags'])} to remove: ", 1, len(note['tags']))
            removed = note['tags'].pop(idx - 1)
            print(f"Removed: {removed}")

        elif choice == "3":
            note['tags'] = []
            print("Cleared all tags")

        else:
            print("Invalid choice.")
            return

        note['updated'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.save_notes()

    # ---------------- Features 11-12: Export ----------------
    def export_note_txt(self):
        """Export single note to.txt file"""
        print("\n--- Export Note to.txt ---")
        note_id = self.get_int("Enter note ID: ")
        note = self.find_note_by_id(note_id)

        if not note:
            print(f"Note {note_id} not found.")
            return

        # Sanitize filename
        safe_title = re.sub(r'[^\w\s-]', '', note['title'])[:50]
        safe_title = re.sub(r'[-\s]+', '_', safe_title)
        filename = f"note_{note['id']}_{safe_title}.txt"

        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(f"{note['title']}\n")
                f.write("=" * len(note['title']) + "\n")
                f.write(f"Created: {note['created']}\n")
                f.write(f"Updated: {note['updated']}\n")
                if note['tags']:
                    f.write(f"Tags: #{' #'.join(note['tags'])}\n")
                f.write("\n")
                f.write(note['content'])
                f.write(f"\n\n---\nWords: {note['word_count']} | Chars: {note['char_count']}\n")

            print(f"Exported to: {filename}")
        except Exception as e:
            print(f"Error exporting: {e}")

    def export_all_markdown(self):
        """Export all notes to single Markdown file"""
        if not self.notes:
            print("\nNo notes to export.")
            return

        filename = f"notes_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"

        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write("# Notes Export\n\n")
                f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Total Notes: {len(self.notes)}\n\n")
                f.write("---\n\n")

                # Sort pinned first
                sorted_notes = sorted(
                    self.notes,
                    key=lambda x: (not x.get('pinned', False), x['updated']),
                    reverse=True
                )

                for note in sorted_notes:
                    f.write(f"## {note['title']}")
                    if note.get('pinned'):
                        f.write(" ★")
                    f.write("\n\n")
                    f.write(f"**ID:** {note['id']} | **Created:** {note['created']} | ")
                    f.write(f"**Updated:** {note['updated']}\n")
                    if note['tags']:
                        f.write(f"**Tags:** `{'` `'.join(note['tags'])}`\n")
                    f.write(f"**Stats:** {note['word_count']} words, {note['char_count']} chars\n\n")
                    f.write(f"{note['content']}\n\n")
                    f.write("---\n\n")

            print(f"Exported {len(self.notes)} notes to: {filename}")
        except Exception as e:
            print(f"Error exporting: {e}")

    # ---------------- Feature 13: Stats ----------------
    def show_stats(self):
        """Show statistics and tag cloud"""
        if not self.notes:
            print("\nNo notes yet.")
            return

        total = len(self.notes)
        total_words = sum(n['word_count'] for n in self.notes)
        total_chars = sum(n['char_count'] for n in self.notes)
        avg_words = total_words / total if total > 0 else 0

        # Tag stats
        all_tags = []
        for note in self.notes:
            all_tags.extend(note['tags'])
        tag_counter = Counter(all_tags)

        # Oldest and newest
        oldest = min(self.notes, key=lambda x: x['created'])
        newest = max(self.notes, key=lambda x: x['created'])

        print("\n" + "="*50)
        print(" NOTES STATS")
        print("="*50)
        print(f"Total Notes: {total}")
        print(f"Total Words: {total_words:,}")
        print(f"Total Characters: {total_chars:,}")
        print(f"Average Words per Note: {avg_words:.1f}")
        print(f"\nOldest Note: {oldest['title'][:30]} ({oldest['created'][:10]})")
        print(f"Newest Note: {newest['title'][:30]} ({newest['created'][:10]})")

        if tag_counter:
            print(f"\nTag Cloud - Top 10:")
            print("-" * 40)
            for tag, count in tag_counter.most_common(10):
                bar = '█' * count
                print(f"#{tag:<15} {count:>3} {bar}")
        print("="*50)

    # ---------------- Feature 14: Clear All ----------------
    def clear_all_notes(self):
        """Delete all notes"""
        if not self.notes:
            print("\nNo notes to clear.")
            return

        print(f"\nFound {len(self.notes)} notes.")
        confirm = input("Delete ALL notes? Type 'DELETE' to confirm: ")
        if confirm == 'DELETE':
            self.notes = []
            self.save_notes()
            print("All notes deleted.")
        else:
            print("Cancelled.")

    def run(self):
        """Main program loop"""
        print("Welcome to Note Taking App!")
        print("Create, search, tag, and export your notes.")

        while True:
            self.display_menu()
            choice = input("Choose 1-15: ").strip()

            if choice == "1":
                self.create_note()
            elif choice == "2":
                self.view_all_notes()
            elif choice == "3":
                self.view_pinned_notes()
            elif choice == "4":
                self.read_note()
            elif choice == "5":
                self.search_notes()
            elif choice == "6":
                self.filter_by_tag()
            elif choice == "7":
                self.edit_note()
            elif choice == "8":
                self.delete_note()
            elif choice == "9":
                self.toggle_pin()
            elif choice == "10":
                self.manage_tags()
            elif choice == "11":
                self.export_note_txt()
            elif choice == "12":
                self.export_all_markdown()
            elif choice == "13":
                self.show_stats()
            elif choice == "14":
                self.clear_all_notes()
            elif choice == "15":
                print("\nNotes saved to notes.json. Goodbye!")
                break
            else:
                print("Please pick 1-15.")

            input("\nPress Enter to continue...")

if __name__ == "__main__":
    app = NoteApp()
    app.run()