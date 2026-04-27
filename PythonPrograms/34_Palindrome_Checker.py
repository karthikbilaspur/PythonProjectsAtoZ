import json
import os
import re
import string
from datetime import datetime
from collections import Counter

HISTORY_FILE = "palindrome_history.json"

class PalindromeChecker:
    """Full featured palindrome checker with extras"""

    def __init__(self):
        self.history = self.load_history()
        self.last_check = None

    def load_history(self):
        """Load past checks from file"""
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

    def add_to_history(self, data):
        """Record a check with timestamp"""
        entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            **data
        }
        self.history.append(entry)
        self.save_history()
        self.last_check = data

    def display_menu(self):
        """Main menu"""
        print("\n" + "="*60)
        print(" PALINDROME CHECKER DELUXE")
        print("="*60)
        if self.last_check:
            text = self.last_check.get('original', 'N/A')
            result = self.last_check.get('is_palindrome', False)
            display = text[:30] + "..." if len(text) > 30 else text
            print(f"Last: '{display}' -> {'Palindrome' if result else 'Not'}")
        print("-" * 60)
        print("1. Check Single Word or Sentence")
        print("2. Strict Mode: Include spaces and punctuation")
        print("3. Number Palindrome: 12321, 45654")
        print("4. Batch Check: Multiple lines at once")
        print("5. File Checker: Check every line in a.txt file")
        print("6. Find Longest Palindrome in Text")
        print("7. Find All Palindromes in Text")
        print("8. Palindrome Stats: From history")
        print("9. Palindrome Generator: Make one")
        print("10. View History")
        print("11. Clear History")
        print("12. Quit")
        print("="*60)

    def clean_text(self, text, strict=False):
        """Remove spaces, punctuation, lowercase. Or keep all if strict"""
        if strict:
            return text
        # Keep only alphanumeric, lowercase
        cleaned = re.sub(r'[^a-zA-Z0-9]', '', text).lower()
        return cleaned

    def is_palindrome(self, text, strict=False):
        """Core check: text == reverse of text"""
        if not text:
            return False, "Empty string"

        cleaned = self.clean_text(text, strict)
        if not cleaned:
            return False, "No alphanumeric characters"

        reversed_text = cleaned[::-1]
        result = cleaned == reversed_text

        if result:
            reason = f"Reads same forwards and backwards: '{cleaned}'"
        else:
            # Find where it breaks
            for i in range(len(cleaned)):
                if cleaned[i]!= reversed_text[i]:
                    reason = f"Breaks at position {i+1}: '{cleaned[i]}' vs '{reversed_text[i]}'"
                    break
            else:
                reason = "Not a palindrome"

        return result, reason

    def get_input(self, prompt="Enter text: "):
        """Get text from user"""
        return input(prompt).strip()

    # ---------------- Feature 1: Single Check ----------------
    def check_single(self):
        """Check one word or sentence, ignore case/space/punct"""
        print("\n--- Single Palindrome Check ---")
        print("Ignores spaces, punctuation, and case")
        text = self.get_input("Enter word or sentence: ")

        if not text:
            print("Nothing entered.")
            return

        result, reason = self.is_palindrome(text, strict=False)
        cleaned = self.clean_text(text, False)

        print("\n" + "-" * 50)
        print(f"Original: {text}")
        print(f"Cleaned: {cleaned}")
        print(f"Reversed: {cleaned[::-1]}")
        print(f"Result: {'PALINDROME!' if result else 'Not a palindrome'}")
        print(f"Reason: {reason}")
        print("-" * 50)

        self.add_to_history({
            "mode": "Single",
            "original": text,
            "cleaned": cleaned,
            "is_palindrome": result,
            "strict": False
        })

    # ---------------- Feature 2: Strict Mode ----------------
    def check_strict(self):
        """Check with spaces and punctuation included"""
        print("\n--- Strict Mode: Spaces & Punctuation Count ---")
        print("Example: 'race car' is NOT palindrome in strict mode")
        text = self.get_input("Enter text: ")

        if not text:
            print("Nothing entered.")
            return

        result, reason = self.is_palindrome(text, strict=True)

        print("\n" + "-" * 50)
        print(f"Original: {text}")
        print(f"Reversed: {text[::-1]}")
        print(f"Result: {'PALINDROME!' if result else 'Not a palindrome'}")
        print(f"Reason: {reason}")
        print("-" * 50)

        self.add_to_history({
            "mode": "Strict",
            "original": text,
            "is_palindrome": result,
            "strict": True
        })

    # ---------------- Feature 3: Number Palindrome ----------------
    def check_number(self):
        """Check if number is palindrome"""
        print("\n--- Number Palindrome Check ---")
        print("Examples: 121, 12321, 45654")
        text = self.get_input("Enter number: ")

        # Validate it's actually a number
        if not text.isdigit():
            print("That doesn't look like a positive integer.")
            return

        result, reason = self.is_palindrome(text, strict=True) # numbers are strict by nature

        print("\n" + "-" * 40)
        print(f"Number: {text}")
        print(f"Reversed: {text[::-1]}")
        print(f"Result: {'PALINDROME!' if result else 'Not a palindrome'}")
        print("-" * 40)

        self.add_to_history({
            "mode": "Number",
            "original": text,
            "is_palindrome": result
        })

    # ---------------- Feature 4: Batch Check ----------------
    def batch_check(self):
        """Check multiple lines at once"""
        print("\n--- Batch Check ---")
        print("Enter multiple words/sentences. Type 'END' on new line when done.")
        lines = []
        while True:
            line = input()
            if line.strip().upper() == "END":
                break
            if line.strip():
                lines.append(line.strip())

        if not lines:
            print("No input given.")
            return

        print(f"\n--- Checking {len(lines)} Items ---")
        print(f"{'Text':<30} | {'Palindrome?':<12} | {'Cleaned'}")
        print("-" * 70)

        results = []
        for line in lines:
            result, _ = self.is_palindrome(line, strict=False)
            cleaned = self.clean_text(line, False)
            result_str = "Yes" if result else "No"
            display = line[:28] + ".." if len(line) > 30 else line
            print(f"{display:<30} | {result_str:<12} | {cleaned}")
            results.append({"text": line, "is_palindrome": result})

        pal_count = sum(1 for r in results if r["is_palindrome"])
        print("-" * 70)
        print(f"Total: {pal_count}/{len(lines)} are palindromes")

        self.add_to_history({
            "mode": "Batch",
            "count": len(lines),
            "palindrome_count": pal_count,
            "items": results[:10] # save first 10 to avoid huge files
        })

    # ---------------- Feature 5: File Checker ----------------
    def file_checker(self):
        """Check every line in a text file"""
        print("\n--- File Checker ---")
        filepath = self.get_input("Enter path to.txt file: ")

        if not os.path.exists(filepath):
            print(f"File not found: {filepath}")
            return

        if not filepath.lower().endswith('.txt'):
            confirm = input("File doesn't end in.txt. Continue anyway? y/n: ").lower()
            if confirm!= 'y':
                return

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                lines = [line.strip() for line in f if line.strip()]
        except Exception as e:
            print(f"Error reading file: {e}")
            return

        if not lines:
            print("File is empty or has no text lines.")
            return

        print(f"\nChecking {len(lines)} lines from {os.path.basename(filepath)}...")
        palindromes = []
        non_palindromes = []

        for line in lines:
            result, _ = self.is_palindrome(line, strict=False)
            if result:
                palindromes.append(line)
            else:
                non_palindromes.append(line)

        print("\n" + "-" * 50)
        print(f"Total Lines: {len(lines)}")
        print(f"Palindromes Found: {len(palindromes)}")
        print("-" * 50)

        if palindromes:
            print("\nPalindromes:")
            for i, p in enumerate(palindromes[:20], 1): # show first 20
                display = p[:60] + "..." if len(p) > 60 else p
                print(f"{i}. {display}")
            if len(palindromes) > 20:
                print(f"... and {len(palindromes) - 20} more")

        self.add_to_history({
            "mode": "File",
            "file": os.path.basename(filepath),
            "total_lines": len(lines),
            "palindrome_count": len(palindromes)
        })

    # ---------------- Feature 6: Longest Palindrome ----------------
    def find_longest_palindrome(self):
        """Find longest palindromic substring in text"""
        print("\n--- Find Longest Palindrome in Text ---")
        text = self.get_input("Enter text or paragraph: ")

        if not text:
            print("Nothing entered.")
            return

        # Clean but keep track of original positions
        cleaned = self.clean_text(text, False)
        if len(cleaned) < 2:
            print("Not enough alphanumeric characters to check.")
            return

        longest = ""
        # Check all substrings - O(n^2) but fine for short text
        for i in range(len(cleaned)):
            for j in range(i + 1, len(cleaned) + 1):
                substr = cleaned[i:j]
                if substr == substr[::-1] and len(substr) > len(longest):
                    longest = substr

        print("\n" + "-" * 50)
        print(f"Original Text: {text[:100]}{'...' if len(text) > 100 else ''}")
        print(f"Cleaned Text: {cleaned[:100]}{'...' if len(cleaned) > 100 else ''}")
        if longest:
            print(f"Longest Palindrome: '{longest}'")
            print(f"Length: {len(longest)} characters")
        else:
            print("No palindrome longer than 1 character found.")
        print("-" * 50)

        self.add_to_history({
            "mode": "Longest",
            "original": text[:100],
            "longest_found": longest,
            "length": len(longest)
        })

    # ---------------- Feature 7: Find All Palindromes ----------------
    def find_all_palindromes(self):
        """Find all palindromic words in text"""
        print("\n--- Find All Palindromes in Text ---")
        text = self.get_input("Enter text or paragraph: ")

        # Split into words, keep alphanumeric only
        words = re.findall(r'\b\w+\b', text)
        palindromes = []

        for word in words:
            if len(word) > 1: # ignore single letters
                result, _ = self.is_palindrome(word, strict=False)
                if result:
                    palindromes.append(word.lower())

        # Remove duplicates but keep order
        unique_pals = []
        seen = set()
        for p in palindromes:
            if p not in seen:
                unique_pals.append(p)
                seen.add(p)

        print("\n" + "-" * 50)
        print(f"Total Words Checked: {len(words)}")
        print(f"Palindromes Found: {len(unique_pals)}")
        if unique_pals:
            print("\nPalindromic Words:")
            for i in range(0, len(unique_pals), 5):
                print(" ".join(unique_pals[i:i+5]))
        print("-" * 50)

    # ---------------- Feature 8: Stats ----------------
    def show_stats(self):
        """Stats from history"""
        if not self.history:
            print("\nNo history yet. Check some palindromes first!")
            return

        total = len(self.history)
        pal_count = sum(1 for h in self.history if h.get('is_palindrome', False))

        # Count by mode
        mode_counter = Counter(h.get('mode', 'Unknown') for h in self.history)

        # Longest palindrome checked
        longest = ""
        for h in self.history:
            cleaned = h.get('cleaned', '')
            if len(cleaned) > len(longest):
                longest = cleaned

        print("\n--- Palindrome Stats ---")
        print(f"Total Checks: {total}")
        print(f"Palindromes: {pal_count}")
        print(f"Non-Palindromes: {total - pal_count}")
        if total > 0:
            print(f"Success Rate: {pal_count/total*100:.1f}%")
        print(f"\nChecks by Mode:")
        for mode, count in mode_counter.most_common():
            print(f" {mode}: {count}")
        if longest:
            print(f"\nLongest Palindrome Checked: '{longest}' ({len(longest)} chars)")
        print("-" * 30)

    # ---------------- Feature 9: Generator ----------------
    def palindrome_generator(self):
        """Help user make a palindrome"""
        print("\n--- Palindrome Generator ---")
        print("1. Mirror: Make 'hello' -> 'helloolleh'")
        print("2. Sandwich: Make 'race' -> 'racecar'")
        print("3. Random: Generate random palindrome")

        choice = input("Pick 1-3: ").strip()

        if choice == "1":
            base = self.get_input("Enter base text: ")
            cleaned = self.clean_text(base, False)
            mirror = cleaned + cleaned[::-1]
            print(f"\nMirrored Palindrome: {mirror}")

        elif choice == "2":
            base = self.get_input("Enter base text: ")
            cleaned = self.clean_text(base, False)
            sandwich = cleaned + cleaned[-2::-1] # drop last char to avoid 'raceecar'
            print(f"\nSandwich Palindrome: {sandwich}")

        elif choice == "3":
            length = self.get_int("Length of palindrome: ")
            if length < 1 or length > 50:
                print("Keep length between 1 and 50.")
                return

            half = length // 2
            first_half = ''.join(random.choice(string.ascii_lowercase) for _ in range(half))
            if length % 2 == 0:
                palindrome = first_half + first_half[::-1]
            else:
                middle = random.choice(string.ascii_lowercase)
                palindrome = first_half + middle + first_half[::-1]
            print(f"\nRandom Palindrome: {palindrome}")

        else:
            print("Invalid choice.")

    # ---------------- History ----------------
    def view_history(self):
        """Show recent checks"""
        if not self.history:
            print("\nNo history yet.")
            return

        print("\n--- History: Last 20 ---")
        for i, entry in enumerate(self.history[-20:], 1):
            mode = entry.get('mode', 'Unknown')
            original = entry.get('original', 'N/A')
            is_pal = entry.get('is_palindrome', False)
            display = original[:35] + "..." if len(original) > 35 else original
            result_str = "Yes" if is_pal else "No"
            print(f"{i}. [{entry['timestamp']}] {mode} | '{display}' | Palindrome: {result_str}")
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
        print("Welcome to Palindrome Checker Deluxe!")
        print("Checks words, sentences, numbers. Ignores case, spaces, punctuation.")
        print("Examples: 'racecar', 'A man a plan a canal Panama', '12321'")

        while True:
            self.display_menu()
            choice = input("Choose 1-12: ").strip()

            if choice == "1":
                self.check_single()
            elif choice == "2":
                self.check_strict()
            elif choice == "3":
                self.check_number()
            elif choice == "4":
                self.batch_check()
            elif choice == "5":
                self.file_checker()
            elif choice == "6":
                self.find_longest_palindrome()
            elif choice == "7":
                self.find_all_palindromes()
            elif choice == "8":
                self.show_stats()
            elif choice == "9":
                self.palindrome_generator()
            elif choice == "10":
                self.view_history()
            elif choice == "11":
                self.clear_history()
            elif choice == "12":
                print("\nPalindrome: 'never odd or even'. Goodbye!")
                break
            else:
                print("Please pick 1-12.")

            input("\nPress Enter to continue...")

if __name__ == "__main__":
    checker = PalindromeChecker()
    checker.run()
    