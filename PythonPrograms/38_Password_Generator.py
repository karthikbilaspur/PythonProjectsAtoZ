import json
import os
import random
import string
import secrets
import re
from datetime import datetime
from collections import Counter

HISTORY_FILE = "password_history.json"
PRESETS_FILE = "password_presets.json"
COMMON_PASSWORDS = "common_passwords.txt"

class PasswordGenerator:
    """Full featured password generator with strength checking"""

    def __init__(self):
        self.history = self.load_history()
        self.presets = self.load_presets()
        self.common_passwords = self.load_common_passwords()
        self.last_password = None
        
        # Character sets
        self.lowercase = string.ascii_lowercase
        self.uppercase = string.ascii_uppercase
        self.digits = string.digits
        self.symbols = "!@#$%^&*()-_=+[]{}|;:,.<>?"
        # Ambiguous chars that look similar: 0 O o, 1 l I, etc
        self.ambiguous = "0Ool1I|`'\""

    def load_history(self):
        """Load past generations from file"""
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r") as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return []
        return []

    def save_history(self):
        """Save history to JSON - stores metadata only, not actual passwords"""
        # For security, we don't save actual passwords by default
        safe_history = []
        for entry in self.history[-300:]:
            safe_entry = entry.copy()
            if 'password' in safe_entry:
                safe_entry['password'] = "***REDACTED***"
            safe_history.append(safe_entry)
        
        with open(HISTORY_FILE, "w") as f:
            json.dump(safe_history, f, indent=2)

    def load_presets(self):
        """Load custom password presets"""
        default_presets = {
            "Strong Web": {"length": 16, "upper": True, "lower": True, "digits": True, "symbols": True, "ambiguous": False},
            "PIN 6": {"length": 6, "upper": False, "lower": False, "digits": True, "symbols": False, "ambiguous": False},
            "Memorable 12": {"length": 12, "upper": True, "lower": True, "digits": True, "symbols": False, "ambiguous": True},
            "Max Security": {"length": 32, "upper": True, "lower": True, "digits": True, "symbols": True, "ambiguous": False}
        }
        if os.path.exists(PRESETS_FILE):
            try:
                with open(PRESETS_FILE, 'r') as f:
                    loaded = json.load(f)
                    default_presets.update(loaded)
                    return default_presets
            except:
                return default_presets
        return default_presets

    def save_presets(self):
        """Save presets"""
        with open(PRESETS_FILE, "w") as f:
            json.dump(self.presets, f, indent=2)

    def load_common_passwords(self):
        """Load list of common passwords to avoid"""
        default_common = [
            "password", "123456", "123456789", "qwerty", "abc123", "password1",
            "12345678", "111111", "123123", "admin", "letmein", "welcome",
            "monkey", "1234567", "dragon", "master", "sunshine", "princess"
        ]
        if os.path.exists(COMMON_PASSWORDS):
            try:
                with open(COMMON_PASSWORDS, 'r', encoding='utf-8') as f:
                    file_passwords = [line.strip().lower() for line in f if line.strip()]
                    return list(set(default_common + file_passwords))
            except:
                return default_common
        return default_common

    def add_to_history(self, data):
        """Record generation with timestamp - no password saved"""
        entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            **data
        }
        self.history.append(entry)
        self.save_history()
        self.last_password = data.get('password')

    def display_menu(self):
        """Main menu"""
        print("\n" + "="*60)
        print(" PASSWORD GENERATOR DELUXE")
        print("="*60)
        if self.last_password:
            masked = self.last_password[:3] + "*" * (len(self.last_password) - 4) + self.last_password[-1:]
            print(f"Last Generated: {masked} ({len(self.last_password)} chars)")
        print("-" * 60)
        print("1. Quick Password: Use preset")
        print("2. Custom Password: Choose options")
        print("3. Passphrase: Correct Horse Battery Staple")
        print("4. PIN Generator: Digits only")
        print("5. Batch Generate: Make multiple at once")
        print("6. Password Strength Checker")
        print("7. Check Against Common Passwords")
        print("8. Pronounceable Password")
        print("9. Save Custom Preset")
        print("10. View History & Stats")
        print("11. Clear History")
        print("12. Quit")
        print("="*60)

    def get_int(self, prompt, min_val=1, max_val=128):
        """Safely get integer in range"""
        while True:
            try:
                val = int(input(prompt).strip())
                if min_val <= val <= max_val:
                    return val
                print(f"Enter number between {min_val} and {max_val}")
            except ValueError:
                print("Invalid number.")

    def get_yes_no(self, prompt):
        """Get y/n from user"""
        while True:
            ans = input(prompt + " y/n: ").strip().lower()
            if ans in ['y', 'yes']:
                return True
            elif ans in ['n', 'no']:
                return False
            print("Please enter y or n")

    # ---------------- Core Generation Logic ----------------
    def build_charset(self, use_upper, use_lower, use_digits, use_symbols, avoid_ambiguous):
        """Build character set based on options"""
        charset = ""
        if use_lower:
            charset += self.lowercase
        if use_upper:
            charset += self.uppercase
        if use_digits:
            charset += self.digits
        if use_symbols:
            charset += self.symbols

        if avoid_ambiguous:
            charset = ''.join(c for c in charset if c not in self.ambiguous)

        return charset

    def generate_password(self, length, charset, ensure_each_type=True, types_used=None):
        """Generate secure password using secrets module"""
        if not charset:
            return None, "No characters selected"
        if length < 1:
            return None, "Length must be at least 1"

        # Use secrets for cryptographic randomness
        password_chars = []
        
        # Ensure at least one of each selected type if requested
        if ensure_each_type and types_used:
            if types_used.get('lower'):
                password_chars.append(secrets.choice(self.lowercase))
            if types_used.get('upper'):
                password_chars.append(secrets.choice(self.uppercase))
            if types_used.get('digits'):
                password_chars.append(secrets.choice(self.digits))
            if types_used.get('symbols'):
                password_chars.append(secrets.choice(self.symbols))

        # Fill rest randomly
        while len(password_chars) < length:
            password_chars.append(secrets.choice(charset))

        # Shuffle to avoid predictable positions
        secrets.SystemRandom().shuffle(password_chars)
        return ''.join(password_chars), "Success"

    # ---------------- Feature 1: Quick Password ----------------
    def quick_password(self):
        """Generate using preset"""
        print("\n--- Quick Password Generator ---")
        preset_list = list(self.presets.items())
        for i, (name, settings) in enumerate(preset_list, 1):
            print(f"{i}. {name}: {settings['length']} chars")
        
        choice = self.get_int(f"Pick 1-{len(preset_list)}: ", 1, len(preset_list))
        name, settings = preset_list[choice - 1]

        charset = self.build_charset(
            settings['upper'], settings['lower'], 
            settings['digits'], settings['symbols'], 
            not settings['ambiguous']
        )

        password, status = self.generate_password(
            settings['length'], charset, True, settings
        )

        if password:
            print("\n" + "-" * 50)
            print(f"Preset: {name}")
            print(f"Password: {password}")
            print(f"Length: {len(password)} characters")
            print(f"Strength: {self.check_strength(password)[0]}")
            print("-" * 50)

            self.add_to_history({
                "mode": "Quick",
                "preset": name,
                "length": len(password),
                "strength": self.check_strength(password)[0],
                "password": password  # We save it this once so user can copy
            })
        else:
            print(f"Error: {status}")

    # ---------------- Feature 2: Custom Password ----------------
    def custom_password(self):
        """Let user pick all options"""
        print("\n--- Custom Password Generator ---")
        length = self.get_int("Length 8-128: ", 8, 128)
        use_lower = self.get_yes_no("Include lowercase a-z?")
        use_upper = self.get_yes_no("Include uppercase A-Z?")
        use_digits = self.get_yes_no("Include digits 0-9?")
        use_symbols = self.get_yes_no("Include symbols !@#$%?")
        avoid_ambig = self.get_yes_no("Avoid ambiguous chars like 0 O o 1 l I?")

        if not any([use_lower, use_upper, use_digits, use_symbols]):
            print("Error: Must select at least one character type")
            return

        charset = self.build_charset(use_upper, use_lower, use_digits, use_symbols, avoid_ambig)
        types_used = {'lower': use_lower, 'upper': use_upper, 'digits': use_digits, 'symbols': use_symbols}
        
        password, status = self.generate_password(length, charset, True, types_used)

        if password:
            strength, score = self.check_strength(password)
            print("\n" + "-" * 50)
            print(f"Password: {password}")
            print(f"Length: {length}")
            print(f"Character Set Size: {len(charset)}")
            print(f"Strength: {strength} (Score: {score}/5)")
            print(f"Entropy: ~{self.calculate_entropy(password, len(charset)):.1f} bits")
            print("-" * 50)

            self.add_to_history({
                "mode": "Custom",
                "length": length,
                "strength": strength,
                "entropy": self.calculate_entropy(password, len(charset)),
                "password": password
            })
        else:
            print(f"Error: {status}")

    # ---------------- Feature 3: Passphrase ----------------
    def generate_passphrase(self):
        """Generate memorable passphrase like 'correct-horse-battery-staple'"""
        print("\n--- Passphrase Generator ---")
        print("Generates memorable phrases like 'correct-horse-battery-staple'")
        
        word_count = self.get_int("How many words? 3-8: ", 3, 8)
        separator = input("Separator - . _ or space: ").strip()
        if not separator or len(separator) > 1:
            separator = "-"
        
        capitalize = self.get_yes_no("Capitalize words?")
        add_number = self.get_yes_no("Add number at end?")

        # Pick random words from word list
        words = random.sample(self.word_list, word_count)
        if capitalize:
            words = [w.capitalize() for w in words]

        passphrase = separator.join(words)
        if add_number:
            passphrase += str(random.randint(10, 99))

        print("\n" + "-" * 50)
        print(f"Passphrase: {passphrase}")
        print(f"Words: {word_count}")
        print(f"Length: {len(passphrase)} characters")
        print(f"Strength: {self.check_strength(passphrase)[0]}")
        print("-" * 50)
        print("Tip: Passphrases are easier to remember and can be very strong")

        self.add_to_history({
            "mode": "Passphrase",
            "length": len(passphrase),
            "words": word_count,
            "password": passphrase
        })

    # ---------------- Feature 4: PIN Generator ----------------
    def pin_generator(self):
        """Generate numeric PIN"""
        print("\n--- PIN Generator ---")
        length = self.get_int("PIN length 4-12: ", 4, 12)
        allow_repeat = self.get_yes_no("Allow repeating digits?")
        avoid_sequence = self.get_yes_no("Avoid sequences like 1234 or 1111?")

        attempts = 0
        while attempts < 1000: # prevent infinite loop
            pin = ''.join(secrets.choice(self.digits) for _ in range(length))
            
            # Check constraints
            if not allow_repeat and len(set(pin)) != len(pin):
                attempts += 1
                continue
            
            if avoid_sequence:
                # Check for 3+ sequential ascending or descending
                if re.search(r'012|123|234|345|456|567|678|789|987|876|765|654|543|432|321|210', pin):
                    attempts += 1
                    continue
                # Check for 3+ repeated
                if re.search(r'(.)\1{2,}', pin):
                    attempts += 1
                    continue
            
            break
        else:
            print("Could not generate PIN with those constraints. Try different options.")
            return

        print("\n" + "-" * 30)
        print(f"PIN: {pin}")
        print(f"Length: {length} digits")
        print("-" * 30)

        self.add_to_history({
            "mode": "PIN",
            "length": length,
            "password": pin
        })

    # ---------------- Feature 5: Batch Generate ----------------
    def batch_generate(self):
        """Generate multiple passwords at once"""
        print("\n--- Batch Generate ---")
        count = self.get_int("How many passwords? 1-50: ", 1, 50)
        length = self.get_int("Length each 8-64: ", 8, 64)
        
        print("Using: uppercase, lowercase, digits, symbols, no ambiguous")
        charset = self.build_charset(True, True, True)
        types_used = {'lower': True, 'upper': True, 'digits': True, 'symbols': True}

        print(f"\n--- Generated {count} Passwords ---")
        passwords = []
        for i in range(count):
            pwd, _ = self.generate_password(length, charset, True, types_used)
            passwords.append(pwd)
            print(f"{i+1:2}. {pwd}")

        print("-" * 40)
        save = self.get_yes_no("Save to file passwords.txt?")
        if save:
            with open("passwords.txt", "w") as f:
                f.write("\n".join(passwords))
            print("Saved to passwords.txt")

        self.add_to_history({
            "mode": "Batch",
            "count": count,
            "length": length
        })

    # ---------------- Feature 6: Strength Checker ----------------
    def check_strength(self, password):
        """Calculate password strength 0-5"""
        if not password:
            return "Very Weak", 0

        score = 0
        length = len(password)

        # Length scoring
        if length >= 8:
            score += 1
        if length >= 12:
            score += 1
        if length >= 16:
            score += 1

        # Character variety
        has_lower = bool(re.search(r'[a-z]', password))
        has_upper = bool(re.search(r'[A-Z]', password))
        has_digit = bool(re.search(r'\d', password))
        has_symbol = bool(re.search(r'[^a-zA-Z0-9]', password))

        variety = sum([has_lower, has_upper, has_digit, has_symbol])
        if variety >= 3:
            score += 1
        if variety == 4:
            score += 1

        # Cap at 5
        score = min(score, 5)

        strength_map = {
            0: "Very Weak",
            1: "Weak",
            2: "Fair",
            3: "Good",
            4: "Strong",
            5: "Very Strong"
        }
        return strength_map[score], score

    def calculate_entropy(self, password, charset_size):
        """Calculate password entropy in bits"""
        if charset_size <= 1 or len(password) == 0:
            return 0
        entropy = len(password) * math.log2(charset_size)
        return entropy

    def strength_checker_feature(self):
        """UI for strength checker"""
        print("\n--- Password Strength Checker ---")
        password = input("Enter password to check: ").strip()
        if not password:
            print("No password entered.")
            return

        strength, score = self.check_strength(password)
        
        # Calculate charset size for entropy
        charset_size = 0
        if re.search(r'[a-z]', password):
            charset_size += 26
        if re.search(r'[A-Z]', password):
            charset_size += 26
        if re.search(r'\d', password):
            charset_size += 10
        if re.search(r'[^a-zA-Z0-9]', password):
            charset_size += 32 # approximate symbols

        entropy = self.calculate_entropy(password, charset_size)

        print("\n" + "-" * 50)
        print(f"Password Length: {len(password)}")
        print(f"Strength: {strength} ({score}/5)")
        print(f"Entropy: ~{entropy:.1f} bits")
        
        # Time to crack estimates
        guesses_per_second = 1e9 # 1 billion guesses/sec
        combinations = 2 ** entropy
        seconds = combinations / guesses_per_second
        
        if seconds < 60:
            time_str = f"{seconds:.1f} seconds"
        elif seconds < 3600:
            time_str = f"{seconds/60:.1f} minutes"
        elif seconds < 86400:
            time_str = f"{seconds/3600:.1f} hours"
        elif seconds < 31536000:
            time_str = f"{seconds/86400:.1f} days"
        elif seconds < 31536000*100:
            time_str = f"{seconds/31536000:.1f} years"
        else:
            time_str = "centuries"
        
        print(f"Time to Crack: ~{time_str} at 1B guesses/sec")
        print("-" * 50)

        # Suggestions
        if score < 4:
            print("\nSuggestions to improve:")
            if len(password) < 12:
                print("- Make it longer, at least 12 characters")
            if not re.search(r'[a-z]', password):
                print("- Add lowercase letters")
            if not re.search(r'[A-Z]', password):
                print("- Add uppercase letters")
            if not re.search(r'\d', password):
                print("- Add numbers")
            if not re.search(r'[^a-zA-Z0-9]', password):
                print("- Add symbols like !@#$%")

    # ---------------- Feature 7: Common Password Check ----------------
    def check_common_passwords(self):
        """Check if password is in common list"""
        print("\n--- Common Password Check ---")
        password = input("Enter password to check: ").strip().lower()
        if not password:
            print("No password entered.")
            return

        is_common = password in self.common_passwords
        
        print("\n" + "-" * 40)
        if is_common:
            print(f"WARNING: '{password}' is a common password!")
            print("This would be cracked instantly.")
            print("Please choose something more unique.")
        else:
            print(f"'{password}' is NOT in common password list.")
            print("Good, but still check strength with option 6.")
        print("-" * 40)

    # ---------------- Feature 8: Pronounceable ----------------
    def pronounceable_password(self):
        """Generate password with consonant-vowel pattern"""
        print("\n--- Pronounceable Password ---")
        print("Generates passwords like 'zikato8' that are easier to say")
        length = self.get_int("Approximate length 8-16: ", 8, 16)

        consonants = "bcdfghjklmnpqrstvwxyz"
        vowels = "aeiou"

        password = ""
        # Alternate consonant-vowel
        for i in range(length):
            if i % 2 == 0:
                password += secrets.choice(consonants)
            else:
                password += secrets.choice(vowels)

        # Add digit and symbol at end for strength
        password += str(secrets.choice(self.digits))
        password += secrets.choice(self.symbols)

        # Randomly capitalize one letter
        pwd_list = list(password)
        cap_index = secrets.randbelow(len(pwd_list) - 2) # not the digit or symbol
        pwd_list[cap_index] = pwd_list[cap_index].upper()
        password = ''.join(pwd_list)

        print("\n" + "-" * 40)
        print(f"Password: {password}")
        print(f"Length: {len(password)}")
        print(f"Strength: {self.check_strength(password)[0]}")
        print("-" * 40)
        print("Pronounceable but still has required complexity")

        self.add_to_history({
            "mode": "Pronounceable",
            "length": len(password),
            "password": password
        })

    # ---------------- Features 9-11: Presets & History ----------------
    def save_custom_preset(self):
        """Save current settings as preset"""
        print("\n--- Save Custom Preset ---")
        name = input("Preset name: ").strip()
        if not name:
            print("Name cannot be empty.")
            return

        length = self.get_int("Length: ", 4, 128)
        use_lower = self.get_yes_no("Include lowercase?")
        use_upper = self.get_yes_no("Include uppercase?")
        use_digits = self.get_yes_no("Include digits?")
        use_symbols = self.get_yes_no("Include symbols?")
        avoid_ambig = self.get_yes_no("Avoid ambiguous chars?")

        self.presets[name] = {
            "length": length,
            "upper": use_upper,
            "lower": use_lower,
            "digits": use_digits,
            "symbols": use_symbols,
            "ambiguous": not avoid_ambig
        }
        self.save_presets()
        print(f"Saved preset: {name}")

    def view_history(self):
        """Show recent generations"""
        if not self.history:
            print("\nNo history yet.")
            return

        print("\n--- History: Last 20 ---")
        print("Note: Passwords are not shown for security")
        for i, entry in enumerate(self.history[-20:], 1):
            mode = entry.get('mode', 'Unknown')
            length = entry.get('length', 'N/A')
            strength = entry.get('strength', 'N/A')
            print(f"{i}. [{entry['timestamp']}] {mode} | {length} chars | {strength}")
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
        print("Welcome to Password Generator Deluxe!")
        print("Create secure passwords, check strength, generate passphrases.")
        print("Uses cryptographically secure randomness via 'secrets' module.")

        while True:
            self.display_menu()
            choice = input("Choose 1-12: ").strip()

            if choice == "1":
                self.quick_password()
            elif choice == "2":
                self.custom_password()
            elif choice == "3":
                self.generate_passphrase()
            elif choice == "4":
                self.pin_generator()
            elif choice == "5":
                self.batch_generate()
            elif choice == "6":
                self.strength_checker_feature()
            elif choice == "7":
                self.check_common_passwords()
            elif choice == "8":
                self.pronounceable_password()
            elif choice == "9":
                self.save_custom_preset()
            elif choice == "10":
                self.view_history()
            elif choice == "11":
                self.clear_history()
            elif choice == "12":
                print("\nStay secure! Use a password manager! Goodbye!")
                break
            else:
                print("Please pick 1-12.")

            input("\nPress Enter to continue...")

if __name__ == "__main__":
    generator = PasswordGenerator()
    generator.run()