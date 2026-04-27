import json
import os
import string
from datetime import datetime
from collections import Counter

HISTORY_FILE = "caesar_history.json"

class CaesarCipher:
    """Full featured Caesar cipher with encryption, decryption, and cracking"""

    def __init__(self):
        self.history = self.load_history()
        self.last_result = None
        # English letter frequency for cracking, most common first
        self.english_freq = "ETAOINSHRDLCUMWFGYPBVKJXQZ"
        self.english_freq_full = {
            'E': 12.7, 'T': 9.1, 'A': 8.2, 'O': 7.5, 'I': 7.0, 'N': 6.7,
            'S': 6.3, 'H': 6.1, 'R': 6.0, 'D': 4.3, 'L': 4.0, 'C': 2.8,
            'U': 2.8, 'M': 2.4, 'W': 2.4, 'F': 2.2, 'G': 2.0, 'Y': 2.0,
            'P': 1.9, 'B': 1.5, 'V': 1.0, 'K': 0.8, 'J': 0.15, 'X': 0.15,
            'Q': 0.10, 'Z': 0.07
        }

    def load_history(self):
        """Load past operations from file"""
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
            json.dump(self.history[-400:], f, indent=2)

    def add_to_history(self, data):
        """Record operation with timestamp"""
        entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            **data
        }
        self.history.append(entry)
        self.save_history()
        self.last_result = data

    def display_menu(self):
        """Main menu"""
        print("\n" + "="*60)
        print(" CAESAR CIPHER DELUXE")
        print("="*60)
        if self.last_result:
            mode = self.last_result.get('mode', 'N/A')
            shift = self.last_result.get('shift', 'N/A')
            text = self.last_result.get('result', 'N/A')
            display = text[:30] + "..." if len(text) > 30 else text
            print(f"Last: {mode} Shift {shift} -> '{display}'")
        print("-" * 60)
        print("1. Encrypt Text")
        print("2. Decrypt Text: Known shift")
        print("3. Brute Force: Try all 25 shifts")
        print("4. Auto Crack: Frequency analysis")
        print("5. ROT13: Special case shift 13")
        print("6. ROT47: ASCII printable chars")
        print("7. Batch File: Encrypt/decrypt.txt file")
        print("8. Custom Alphabet: Not just A-Z")
        print("9. Show Letter Frequency of Text")
        print("10. View History")
        print("11. Clear History")
        print("12. Quit")
        print("="*60)

    def get_text(self, prompt="Enter text: "):
        """Get text input, supports multi-line"""
        print(prompt + " (Type 'END' on new line when done)")
        lines = []
        while True:
            line = input()
            if line.strip().upper() == "END":
                break
            lines.append(line)
        return "\n".join(lines)

    def get_shift(self, prompt="Enter shift 1-25: "):
        """Get valid shift value"""
        while True:
            try:
                shift = int(input(prompt).strip())
                if 1 <= shift <= 25:
                    return shift
                print("Shift must be between 1 and 25")
            except ValueError:
                print("Invalid number. Enter 1-25")

    # ---------------- Core Cipher Logic ----------------
    def shift_char(self, char, shift, alphabet):
        """Shift single character in given alphabet"""
        if char not in alphabet:
            return char # Keep punctuation, spaces, etc
        old_index = alphabet.index(char)
        new_index = (old_index + shift) % len(alphabet)
        return alphabet[new_index]

    def caesar_cipher(self, text, shift, decrypt=False):
        """Encrypt or decrypt using Caesar cipher"""
        if decrypt:
            shift = -shift

        result = []
        upper_alpha = string.ascii_uppercase
        lower_alpha = string.ascii_lowercase

        for char in text:
            if char in upper_alpha:
                result.append(self.shift_char(char, shift, upper_alpha))
            elif char in lower_alpha:
                result.append(self.shift_char(char, shift, lower_alpha))
            else:
                result.append(char) # Keep numbers, punctuation, spaces

        return ''.join(result)

    def rot13(self, text):
        """ROT13 is Caesar with shift 13, encrypt=decrypt"""
        return self.caesar_cipher(text, 13)

    def rot47(self, text):
        """ROT47 for ASCII printable chars 33-126"""
        result = []
        for char in text:
            ascii_val = ord(char)
            if 33 <= ascii_val <= 126:
                # Shift by 47 within printable range
                new_val = 33 + ((ascii_val - 33 + 47) % 94)
                result.append(chr(new_val))
            else:
                result.append(char)
        return ''.join(result)

    # ---------------- Feature 1: Encrypt ----------------
    def encrypt_text(self):
        """Encrypt with user shift"""
        print("\n--- Encrypt Text ---")
        text = self.get_text()
        if not text:
            print("No text entered.")
            return

        shift = self.get_shift()
        encrypted = self.caesar_cipher(text, shift, decrypt=False)

        print("\n" + "-" * 50)
        print(f"Original: {text[:100]}{'...' if len(text) > 100 else ''}")
        print(f"Shift: {shift}")
        print(f"Encrypted: {encrypted[:100]}{'...' if len(encrypted) > 100 else ''}")
        print("-" * 50)

        self.add_to_history({
            "mode": "Encrypt",
            "shift": shift,
            "original": text[:200], # Save preview only
            "result": encrypted[:200]
        })

    # ---------------- Feature 2: Decrypt ----------------
    def decrypt_text(self):
        """Decrypt with known shift"""
        print("\n--- Decrypt Text: Known Shift ---")
        text = self.get_text()
        if not text:
            print("No text entered.")
            return

        shift = self.get_shift()
        decrypted = self.caesar_cipher(text, shift, decrypt=True)

        print("\n" + "-" * 50)
        print(f"Encrypted: {text[:100]}{'...' if len(text) > 100 else ''}")
        print(f"Shift: {shift}")
        print(f"Decrypted: {decrypted[:100]}{'...' if len(decrypted) > 100 else ''}")
        print("-" * 50)

        self.add_to_history({
            "mode": "Decrypt",
            "shift": shift,
            "original": text[:200],
            "result": decrypted[:200]
        })

    # ---------------- Feature 3: Brute Force ----------------
    def brute_force(self):
        """Try all 25 possible shifts"""
        print("\n--- Brute Force: Try All Shifts 1-25 ---")
        text = self.get_text("Enter encrypted text: ")
        if not text:
            print("No text entered.")
            return

        print(f"\nTrying all shifts for: {text[:60]}{'...' if len(text) > 60 else ''}")
        print("-" * 60)
        print(f"{'Shift':<6} | {'Decrypted Text'}")
        print("-" * 60)

        results = []
        for shift in range(1, 26):
            decrypted = self.caesar_cipher(text, shift, decrypt=True)
            display = decrypted[:45] + "..." if len(decrypted) > 45 else decrypted
            print(f"{shift:<6} | {display}")
            results.append({"shift": shift, "text": decrypted})

        print("-" * 60)
        print("Look for the one that makes sense in English!")

        self.add_to_history({
            "mode": "Brute Force",
            "original": text[:200],
            "shifts_tried": 25
        })

    # ---------------- Feature 4: Auto Crack ----------------
    def frequency_analysis(self, text):
        """Get letter frequency ignoring case and non-letters"""
        letters_only = ''.join(c.upper() for c in text if c.isalpha())
        if not letters_only:
            return Counter()
        return Counter(letters_only)

    def score_text_english(self, text):
        """Score how English-like text is using letter frequency"""
        freq = self.frequency_analysis(text)
        if not freq:
            return 0

        total = sum(freq.values())
        score = 0
        # Compare to English frequency
        for letter, expected_pct in self.english_freq_full.items():
            actual_pct = (freq.get(letter, 0) / total) * 100
            # Lower difference = better score
            score += max(0, 10 - abs(expected_pct - actual_pct))
        return score

    def auto_crack(self):
        """Automatically find most likely shift using frequency analysis"""
        print("\n--- Auto Crack: Frequency Analysis ---")
        text = self.get_text("Enter encrypted text: ")
        if not text:
            print("No text entered.")
            return

        letters_only = ''.join(c for c in text if c.isalpha())
        if len(letters_only) < 10:
            print("Warning: Text too short for reliable frequency analysis.")
            print("Brute force option 3 might work better.")

        print("\nAnalyzing...")
        best_score = -1
        best_shift = 0
        best_decrypt = ""

        results = []
        for shift in range(1, 26):
            decrypted = self.caesar_cipher(text, shift, decrypt=True)
            score = self.score_text_english(decrypted)
            results.append((shift, score, decrypted))
            if score > best_score:
                best_score = score
                best_shift = shift
                best_decrypt = decrypted

        # Sort by score
        results.sort(key=lambda x: x[1], reverse=True)

        print(f"\nTop 3 Most Likely Shifts:")
        print("-" * 60)
        for i, (shift, score, decrypted) in enumerate(results[:3], 1):
            display = decrypted[:45] + "..." if len(decrypted) > 45 else decrypted
            print(f"{i}. Shift {shift}: Score {score:.1f} | {display}")
        print("-" * 60)
        print(f"Best Guess: Shift {best_shift}")

        self.add_to_history({
            "mode": "Auto Crack",
            "best_shift": best_shift,
            "best_score": best_score,
            "original": text[:200],
            "result": best_decrypt[:200]
        })

    # ---------------- Feature 5 & 6: ROT13/ROT47 ----------------
    def rot13_feature(self):
        """ROT13 encrypt/decrypt"""
        print("\n--- ROT13 ---")
        print("ROT13 is Caesar shift 13. Applying twice returns original.")
        text = self.get_text()
        if not text:
            print("No text entered.")
            return

        result = self.rot13(text)
        print("\n" + "-" * 50)
        print(f"Input: {text[:100]}{'...' if len(text) > 100 else ''}")
        print(f"ROT13: {result[:100]}{'...' if len(result) > 100 else ''}")
        print("-" * 50)
        print("Note: ROT13(ROT13(text)) = text")

        self.add_to_history({
            "mode": "ROT13",
            "shift": 13,
            "original": text[:200],
            "result": result[:200]
        })

    def rot47_feature(self):
        """ROT47 for ASCII"""
        print("\n--- ROT47 ---")
        print("ROT47 shifts ASCII printable chars 33-126. Also self-inverse.")
        text = self.get_text()
        if not text:
            print("No text entered.")
            return

        result = self.rot47(text)
        print("\n" + "-" * 50)
        print(f"Input: {text[:100]}{'...' if len(text) > 100 else ''}")
        print(f"ROT47: {result[:100]}{'...' if len(result) > 100 else ''}")
        print("-" * 50)

        self.add_to_history({
            "mode": "ROT47",
            "original": text[:200],
            "result": result[:200]
        })

    # ---------------- Feature 7: Batch File ----------------
    def batch_file(self):
        """Encrypt/decrypt entire file"""
        print("\n--- Batch File Processing ---")
        filepath = input("Enter path to.txt file: ").strip()

        if not os.path.exists(filepath):
            print(f"File not found: {filepath}")
            return

        mode = input("Encrypt or Decrypt? e/d: ").strip().lower()
        if mode not in ['e', 'd']:
            print("Invalid choice.")
            return

        decrypt = mode == 'd'
        shift = self.get_shift()

        try:
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                text = f.read()
        except Exception as e:
            print(f"Error reading file: {e}")
            return

        result = self.caesar_cipher(text, shift, decrypt)

        # Save to new file
        base, ext = os.path.splitext(filepath)
        suffix = "_decrypted" if decrypt else "_encrypted"
        out_file = f"{base}{suffix}{ext}"

        try:
            with open(out_file, 'w', encoding='utf-8') as f:
                f.write(result)
            print(f"\nSuccess! Saved to: {out_file}")
            print(f"Processed {len(text):,} characters")
        except Exception as e:
            print(f"Error writing file: {e}")

        self.add_to_history({
            "mode": "Batch File",
            "file": os.path.basename(filepath),
            "operation": "Decrypt" if decrypt else "Encrypt",
            "shift": shift,
            "chars": len(text)
        })

    # ---------------- Feature 8: Custom Alphabet ----------------
    def custom_alphabet(self):
        """Use custom alphabet like only vowels or digits"""
        print("\n--- Custom Alphabet Caesar ---")
        print("Example: Shift only digits 0-9, leave letters alone")
        text = self.get_text()
        if not text:
            print("No text entered.")
            return

        print("\nChoose alphabet:")
        print("1. Digits only: 0123456789")
        print("2. Lowercase only: abc...z")
        print("3. Uppercase only: ABC...Z")
        print("4. Custom: Enter your own")

        choice = input("Pick 1-4: ").strip()
        if choice == "1":
            alphabet = string.digits
        elif choice == "2":
            alphabet = string.ascii_lowercase
        elif choice == "3":
            alphabet = string.ascii_uppercase
        elif choice == "4":
            alphabet = input("Enter custom alphabet: ").strip()
            if len(alphabet) < 2:
                print("Alphabet too short.")
                return
        else:
            print("Invalid choice.")
            return

        max_shift = len(alphabet) - 1
        shift = self.get_int(f"Enter shift 1-{max_shift}: ", 1, max_shift)
        decrypt = self.get_yes_no("Decrypt mode?")

        if decrypt:
            shift = -shift

        result = []
        for char in text:
            if char in alphabet:
                old_idx = alphabet.index(char)
                new_idx = (old_idx + shift) % len(alphabet)
                result.append(alphabet[new_idx])
            else:
                result.append(char)

        result_str = ''.join(result)
        print("\n" + "-" * 50)
        print(f"Alphabet: {alphabet}")
        print(f"Shift: {shift}")
        print(f"Result: {result_str[:100]}{'...' if len(result_str) > 100 else ''}")
        print("-" * 50)

    # ---------------- Feature 9: Letter Frequency ----------------
    def show_frequency(self):
        """Show letter frequency of text"""
        print("\n--- Letter Frequency Analysis ---")
        text = self.get_text()
        if not text:
            print("No text entered.")
            return

        freq = self.frequency_analysis(text)
        if not freq:
            print("No letters found in text.")
            return

        total = sum(freq.values())
        print(f"\nLetter Frequency for: {text[:60]}{'...' if len(text) > 60 else ''}")
        print(f"Total Letters: {total}")
        print("-" * 40)
        print(f"{'Letter':<6} | {'Count':>6} | {'Percent':>8} | Bar")
        print("-" * 40)

        # Sort by frequency
        for letter, count in freq.most_common():
            percent = (count / total) * 100
            bar = '█' * int(percent / 2) # Scale bar
            print(f"{letter:<6} | {count:>6} | {percent:>7.1f}% | {bar}")

        print("-" * 40)

    # ---------------- History ----------------
    def view_history(self):
        """Show recent operations"""
        if not self.history:
            print("\nNo history yet.")
            return

        print("\n--- History: Last 20 ---")
        for i, entry in enumerate(self.history[-20:], 1):
            mode = entry.get('mode', 'Unknown')
            shift = entry.get('shift', 'N/A')
            result = entry.get('result', 'N/A')
            display = result[:30] + "..." if len(result) > 30 else result
            print(f"{i}. [{entry['timestamp']}] {mode} Shift {shift} | '{display}'")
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
        print("Welcome to Caesar Cipher Deluxe!")
        print("Encrypt, decrypt, crack with frequency analysis, batch files.")
        print("Caesar cipher shifts each letter by fixed amount. A->D with shift 3.")

        while True:
            self.display_menu()
            choice = input("Choose 1-12: ").strip()

            if choice == "1":
                self.encrypt_text()
            elif choice == "2":
                self.decrypt_text()
            elif choice == "3":
                self.brute_force()
            elif choice == "4":
                self.auto_crack()
            elif choice == "5":
                self.rot13_feature()
            elif choice == "6":
                self.rot47_feature()
            elif choice == "7":
                self.batch_file()
            elif choice == "8":
                self.custom_alphabet()
            elif choice == "9":
                self.show_frequency()
            elif choice == "10":
                self.view_history()
            elif choice == "11":
                self.clear_history()
            elif choice == "12":
                print("\nAve Caesar! Remember: Shift 3 made 'veni vidi vici' famous. Goodbye!")
                break
            else:
                print("Please pick 1-12.")

            input("\nPress Enter to continue...")

if __name__ == "__main__":
    cipher = CaesarCipher()
    cipher.run()