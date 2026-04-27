import json
import os
import random
import re
from datetime import datetime
from collections import Counter

HISTORY_FILE = "acronym_history.json"
FAVORITES_FILE = "acronym_favorites.json"
DICT_FILE = "common_words.txt"

class AcronymGenerator:
    """Full featured acronym generator with backronyms and validation"""

    def __init__(self):
        self.history = self.load_history()
        self.favorites = self.load_favorites()
        self.word_list = self.load_word_list()
        self.last_result = None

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
        """Save history to JSON"""
        with open(HISTORY_FILE, "w") as f:
            json.dump(self.history[-400:], f, indent=2)

    def load_favorites(self):
        """Load favorite acronyms"""
        if os.path.exists(FAVORITES_FILE):
            try:
                with open(FAVORITES_FILE, "r") as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return []
        return []

    def save_favorites(self):
        """Save favorites to JSON"""
        with open(FAVORITES_FILE, "w") as f:
            json.dump(self.favorites, f, indent=2)

    def load_word_list(self):
        """Load common words for backronym generation"""
        # Small built-in list so it works without files
        default_words = [
            "awesome", "bold", "creative", "dynamic", "efficient", "fast", "great",
            "helpful", "innovative", "jolly", "keen", "logical", "modern", "nice",
            "optimal", "powerful", "quick", "reliable", "smart", "trusty", "unique",
            "vital", "wise", "excellent", "youthful", "zesty", "agile", "brave",
            "cool", "digital", "epic", "fun", "global", "happy", "iconic", "jazz",
            "killer", "lucky", "mega", "neat", "open", "prime", "quality", "rapid",
            "super", "top", "ultra", "vivid", "wild", "extra", "yummy", "zen"
        ]
        if os.path.exists(DICT_FILE):
            try:
                with open(DICT_FILE, 'r', encoding='utf-8') as f:
                    file_words = [line.strip().lower() for line in f if line.strip()]
                    return list(set(default_words + file_words))
            except:
                return default_words
        return default_words

    def add_to_history(self, data):
        """Record a generation with timestamp"""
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
        print(" ACRONYM GENERATOR DELUXE")
        print("="*60)
        if self.last_result:
            acr = self.last_result.get('acronym', 'N/A')
            phrase = self.last_result.get('phrase', 'N/A')
            display = phrase[:35] + "..." if len(phrase) > 35 else phrase
            print(f"Last: {acr} = '{display}'")
        print("-" * 60)
        print("1. Basic Acronym: First letters of words")
        print("2. Smart Acronym: Skip 'the', 'and', 'of'")
        print("3. Reverse Acronym: Make words from letters")
        print("4. Backronym: Funny meaning for existing word")
        print("5. Check if Acronym is Real Word")
        print("6. Acronym Styles: NASA vs N.A.S.A.")
        print("7. Batch Mode: Multiple phrases at once")
        print("8. Random Acronym from Word List")
        print("9. Save to Favorites")
        print("10. View History")
        print("11. View Favorites")
        print("12. Acronym Stats")
        print("13. Quit")
        print("="*60)

    def get_phrase(self, prompt="Enter phrase: "):
        """Get phrase from user"""
        return input(prompt).strip()

    def clean_words(self, phrase, skip_common=False):
        """Extract words, optionally skip common ones"""
        # Remove punctuation, split on whitespace
        words = re.findall(r'\b[a-zA-Z]+\b', phrase)
        if skip_common:
            common = {'the', 'and', 'of', 'for', 'a', 'an', 'to', 'in', 'on', 'at', 'by', 'with'}
            words = [w for w in words if w.lower() not in common]
        return words

    # ---------------- Feature 1: Basic Acronym ----------------
    def basic_acronym(self):
        """First letter of each word"""
        print("\n--- Basic Acronym ---")
        print("Example: 'Portable Document Format' -> PDF")
        phrase = self.get_phrase()
        if not phrase:
            print("No phrase entered.")
            return

        words = self.clean_words(phrase, skip_common=False)
        if not words:
            print("No valid words found.")
            return

        acronym = ''.join(word[0].upper() for word in words)

        print("\n" + "-" * 50)
        print(f"Phrase: {phrase}")
        print(f"Words Used: {' '.join(words)}")
        print(f"Acronym: {acronym}")
        print(f"Length: {len(acronym)} letters")
        print("-" * 50)

        self.add_to_history({
            "mode": "Basic",
            "phrase": phrase,
            "acronym": acronym,
            "words": words
        })

    # ---------------- Feature 2: Smart Acronym ----------------
    def smart_acronym(self):
        """Skip common words like 'the', 'and', 'of'"""
        print("\n--- Smart Acronym: Skip Common Words ---")
        print("Skips: the, and, of, for, a, an, to, in, on, at, by, with")
        print("Example: 'The United States of America' -> USA")
        phrase = self.get_phrase()
        if not phrase:
            print("No phrase entered.")
            return

        all_words = self.clean_words(phrase, False)
        smart_words = self.clean_words(phrase, True)

        if not smart_words:
            print("All words were common. Using basic mode instead.")
            smart_words = all_words

        acronym = ''.join(word[0].upper() for word in smart_words)
        skipped = [w for w in all_words if w not in smart_words]

        print("\n" + "-" * 55)
        print(f"Phrase: {phrase}")
        print(f"All Words: {' '.join(all_words)}")
        if skipped:
            print(f"Skipped: {' '.join(skipped)}")
        print(f"Used Words: {' '.join(smart_words)}")
        print(f"Acronym: {acronym}")
        print("-" * 55)

        self.add_to_history({
            "mode": "Smart",
            "phrase": phrase,
            "acronym": acronym,
            "words": smart_words,
            "skipped": skipped
        })

    # ---------------- Feature 3: Reverse Acronym ----------------
    def reverse_acronym(self):
        """Generate words from each letter"""
        print("\n--- Reverse Acronym ---")
        print("Enter letters like 'NASA' and get words for each")
        letters = self.get_phrase("Enter letters: ").upper()
        letters = re.sub(r'[^A-Z]', '', letters)

        if not letters:
            print("No valid letters found.")
            return

        if len(letters) > 20:
            print("That's long! Limiting to first 20 letters.")
            letters = letters[:20]

        print(f"\nGenerating words for: {letters}")
        print("-" * 50)

        result_words = []
        for letter in letters:
            # Find words starting with that letter
            matches = [w for w in self.word_list if w.startswith(letter.lower())]
            if matches:
                chosen = random.choice(matches).capitalize()
            else:
                chosen = letter # fallback
            result_words.append(chosen)
            print(f"{letter}: {chosen}")

        full_phrase = " ".join(result_words)
        print("-" * 50)
        print(f"Full Phrase: {full_phrase}")

        self.add_to_history({
            "mode": "Reverse",
            "acronym": letters,
            "phrase": full_phrase,
            "words": result_words
        })

    # ---------------- Feature 4: Backronym ----------------
    def backronym_generator(self):
        """Make funny phrase for existing acronym"""
        print("\n--- Backronym Generator ---")
        print("Give meaning to words like FBI, ASAP, YOLO")
        word = self.get_phrase("Enter acronym/word: ").upper()
        word = re.sub(r'[^A-Z]', '', word)

        if not word:
            print("No valid letters found.")
            return

        if len(word) > 15:
            print("Too long! Limiting to 15 letters.")
            word = word[:15]

        # Generate 3 options
        print(f"\nBackronym options for '{word}':")
        print("-" * 55)

        for i in range(3):
            result_words = []
            for letter in word:
                matches = [w for w in self.word_list if w.startswith(letter.lower())]
                if matches:
                    chosen = random.choice(matches).capitalize()
                else:
                    chosen = letter
                result_words.append(chosen)
            phrase = " ".join(result_words)
            print(f"{i+1}. {phrase}")

        print("-" * 55)
        print("Run again for new options!")

        choice = input("Save which option to favorites? 1-3 or Enter to skip: ").strip()
        if choice in ['1', '2', '3']:
            # Regenerate the chosen one to save
            idx = int(choice) - 1
            result_words = []
            for letter in word:
                matches = [w for w in self.word_list if w.startswith(letter.lower())]
                if matches:
                    chosen = random.choice(matches).capitalize()
                else:
                    chosen = letter
                result_words.append(chosen)
            phrase = " ".join(result_words)
            self.favorites.append({"acronym": word, "phrase": phrase})
            self.save_favorites()
            print(f"Saved: {word} = {phrase}")

    # ---------------- Feature 5: Check if Real Word ----------------
    def check_real_word(self):
        """Check if generated acronym is actually a word"""
        print("\n--- Check if Acronym is Real Word ---")
        phrase = self.get_phrase("Enter phrase to make acronym: ")
        if not phrase:
            print("No phrase entered.")
            return

        words = self.clean_words(phrase, True)
        acronym = ''.join(word[0].lower() for word in words)

        is_word = acronym in self.word_list
        # Also check simple plurals
        if not is_word and acronym + 's' in self.word_list:
            is_word = True
            note = f"(found plural '{acronym}s')"
        else:
            note = ""

        print("\n" + "-" * 40)
        print(f"Phrase: {phrase}")
        print(f"Acronym: {acronym.upper()}")
        if is_word:
            print(f"Result: YES! '{acronym}' is a word {note}")
        else:
            print(f"Result: No, '{acronym}' is not in our word list")
        print("-" * 40)

        # Show similar words
        similar = [w for w in self.word_list if w.startswith(acronym[:2]) and len(w) <= len(acronym)+2][:5]
        if similar:
            print(f"Similar words: {', '.join(similar)}")

    # ---------------- Feature 6: Acronym Styles ----------------
    def acronym_styles(self):
        """Show different formatting styles"""
        print("\n--- Acronym Styles ---")
        phrase = self.get_phrase()
        if not phrase:
            print("No phrase entered.")
            return

        words = self.clean_words(phrase, True)
        if not words:
            print("No valid words found.")
            return

        letters = [w[0].upper() for w in words]

        print("\n" + "-" * 40)
        print(f"Phrase: {phrase}")
        print("\nStyle Options:")
        print(f"1. Basic: {''.join(letters)}")
        print(f"2. Periods: {'.'.join(letters)}.")
        print(f"3. Spaced: {' '.join(letters)}")
        print(f"4. Lowercase: {''.join(letters).lower()}")
        print(f"5. CamelCase: {letters[0] + ''.join(l.lower() for l in letters[1:])}")
        print("-" * 40)

    # ---------------- Feature 7: Batch Mode ----------------
    def batch_mode(self):
        """Generate acronyms for multiple phrases"""
        print("\n--- Batch Mode ---")
        print("Enter phrases one per line. Type 'END' when done.")
        phrases = []
        while True:
            line = input()
            if line.strip().upper() == "END":
                break
            if line.strip():
                phrases.append(line.strip())

        if not phrases:
            print("No phrases entered.")
            return

        print(f"\n--- Processing {len(phrases)} Phrases ---")
        print(f"{'Acronym':<10} | {'Phrase'}")
        print("-" * 60)

        results = []
        for phrase in phrases:
            words = self.clean_words(phrase, True)
            acronym = ''.join(word[0].upper() for word in words) if words else ""
            display = phrase[:45] + "..." if len(phrase) > 45 else phrase
            print(f"{acronym:<10} | {display}")
            results.append({"phrase": phrase, "acronym": acronym})

        print("-" * 60)

        self.add_to_history({
            "mode": "Batch",
            "count": len(phrases),
            "results": results[:10] # save first 10
        })

    # ---------------- Feature 8: Random Acronym ----------------
    def random_acronym(self):
        """Generate random acronym from word list"""
        print("\n--- Random Acronym Generator ---")
        length = self.get_int("How many letters? 2-10: ")
        if length < 2 or length > 10:
            print("Keeping it between 2 and 10.")
            length = max(2, min(10, length))

        # Pick random words and take first letters
        random_words = random.sample(self.word_list, length)
        acronym = ''.join(word[0].upper() for word in random_words)
        phrase = ' '.join(w.capitalize() for w in random_words)

        print("\n" + "-" * 50)
        print(f"Random Acronym: {acronym}")
        print(f"From Words: {phrase}")
        print("-" * 50)

        self.add_to_history({
            "mode": "Random",
            "acronym": acronym,
            "phrase": phrase,
            "words": random_words
        })

    # ---------------- Features 9-11: Favorites & History ----------------
    def save_to_favorites(self):
        """Save last result to favorites"""
        if not self.last_result:
            print("\nNo recent acronym to save. Generate one first!")
            return

        if self.last_result in self.favorites:
            print("Already in favorites!")
            return

        self.favorites.append(self.last_result)
        self.save_favorites()
        acr = self.last_result.get('acronym', 'N/A')
        print(f"\nSaved to favorites: {acr}")

    def view_history(self):
        """Show recent generations"""
        if not self.history:
            print("\nNo history yet.")
            return

        print("\n--- History: Last 20 ---")
        for i, entry in enumerate(self.history[-20:], 1):
            mode = entry.get('mode', 'Unknown')
            acr = entry.get('acronym', 'N/A')
            phrase = entry.get('phrase', 'N/A')
            display = phrase[:30] + "..." if len(phrase) > 30 else phrase
            print(f"{i}. [{entry['timestamp']}] {mode} | {acr} = '{display}'")
        print("-" * 40)

    def view_favorites(self):
        """Show saved favorites"""
        if not self.favorites:
            print("\nNo favorites yet. Save some first!")
            return

        print("\n--- Favorite Acronyms ---")
        for i, fav in enumerate(self.favorites, 1):
            acr = fav.get('acronym', 'N/A')
            phrase = fav.get('phrase', 'N/A')
            print(f"{i}. {acr} = {phrase}")
        print("-" * 40)

    def acronym_stats(self):
        """Stats from history"""
        if not self.history:
            print("\nNo history yet. Generate some acronyms first!")
            return

        total = len(self.history)
        mode_counter = Counter(h.get('mode', 'Unknown') for h in self.history)

        # Average length
        lengths = [len(h.get('acronym', '')) for h in self.history if h.get('acronym')]
        avg_len = sum(lengths) / len(lengths) if lengths else 0

        # Most common first letter
        first_letters = [h.get('acronym', '')[0] for h in self.history if h.get('acronym')]
        letter_counter = Counter(first_letters)

        print("\n--- Acronym Stats ---")
        print(f"Total Generated: {total}")
        print(f"Average Length: {avg_len:.1f} letters")
        print(f"\nBy Mode:")
        for mode, count in mode_counter.most_common():
            print(f" {mode}: {count}")
        if letter_counter:
            print(f"\nMost Common First Letter: {letter_counter.most_common(1)[0][0]}")
        print("-" * 30)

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
        print("Welcome to Acronym Generator Deluxe!")
        print("Make acronyms, backronyms, check if they're real words.")
        print("Examples: NASA, SCUBA, LASER, POTUS")

        while True:
            self.display_menu()
            choice = input("Choose 1-13: ").strip()

            if choice == "1":
                self.basic_acronym()
            elif choice == "2":
                self.smart_acronym()
            elif choice == "3":
                self.reverse_acronym()
            elif choice == "4":
                self.backronym_generator()
            elif choice == "5":
                self.check_real_word()
            elif choice == "6":
                self.acronym_styles()
            elif choice == "7":
                self.batch_mode()
            elif choice == "8":
                self.random_acronym()
            elif choice == "9":
                self.save_to_favorites()
            elif choice == "10":
                self.view_history()
            elif choice == "11":
                self.view_favorites()
            elif choice == "12":
                self.acronym_stats()
            elif choice == "13":
                print("\nNASA: Not Another Silly Acronym. Goodbye!")
                break
            else:
                print("Please pick 1-13.")

            input("\nPress Enter to continue...")

if __name__ == "__main__":
    generator = AcronymGenerator()
    generator.run()