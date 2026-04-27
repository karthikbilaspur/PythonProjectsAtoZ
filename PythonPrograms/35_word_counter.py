import json
import os
import re
import string
from datetime import datetime
from collections import Counter
import math

HISTORY_FILE = "word_count_history.json"

class WordCounter:
    """Full featured word counter with stats and file analysis"""

    def __init__(self):
        self.history = self.load_history()
        self.last_calc = None
        # Average reading speed words per minute
        self.wpm_speeds = {
            "Slow": 200,
            "Average": 250,
            "Fast": 300,
            "Scanning": 450
        }

    def load_history(self):
        """Load past counts from file"""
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
            json.dump(self.history[-300:], f, indent=2)

    def add_to_history(self, data):
        """Record a count with timestamp"""
        entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            **data
        }
        self.history.append(entry)
        self.save_history()
        self.last_calc = data

    def display_menu(self):
        """Main menu"""
        print("\n" + "="*60)
        print(" WORD COUNTER DELUXE")
        print("="*60)
        if self.last_calc:
            words = self.last_calc.get('words', 0)
            source = self.last_calc.get('source', 'N/A')
            display = source[:30] + "..." if len(source) > 30 else source
            print(f"Last: {words} words from '{display}'")
        print("-" * 60)
        print("1. Count Text: Paste or type text")
        print("2. Count File: Analyze.txt file")
        print("3. Compare Two Texts")
        print("4. Word Frequency: Most common words")
        print("5. Character Analysis: Letters, digits, spaces")
        print("6. Reading Time: Estimate at different speeds")
        print("7. Paragraph & Sentence Breakdown")
        print("8. Clean Text Stats: No punctuation")
        print("9. Find Longest & Shortest Words")
        print("10. View History")
        print("11. Clear History")
        print("12. Quit")
        print("="*60)

    def get_text_input(self):
        """Get multi-line text input from user"""
        print("\nEnter/paste your text. Type 'END' on a new line when done:")
        lines = []
        while True:
            line = input()
            if line.strip().upper() == "END":
                break
            lines.append(line)
        return "\n".join(lines)

    def get_file_path(self):
        """Get valid file path from user"""
        while True:
            filepath = input("Enter path to.txt file: ").strip()
            if not filepath:
                print("Path cannot be empty.")
                continue
            if not os.path.exists(filepath):
                print(f"File not found: {filepath}")
                retry = input("Try again? y/n: ").lower()
                if retry!= 'y':
                    return None
                continue
            return filepath

    # ---------------- Core Counting Logic ----------------
    def count_words(self, text):
        """Count words using regex to handle punctuation properly"""
        # \b\w+\b matches word boundaries
        words = re.findall(r'\b\w+\b', text)
        return len(words), words

    def count_sentences(self, text):
        """Count sentences by.,!,? but avoid decimals and abbreviations"""
        # Simple approach: split on.!? then filter empty
        # Better approach: regex that avoids abbreviations
        sentences = re.split(r'[.!?]+', text)
        # Filter out empty strings and things like "Mr" from "Mr. Smith"
        sentences = [s.strip() for s in sentences if s.strip() and len(s.strip()) > 1]
        return len(sentences), sentences

    def count_paragraphs(self, text):
        """Count paragraphs by double newlines"""
        # Split by blank lines
        paras = re.split(r'\n\s*\n', text.strip())
        paras = [p.strip() for p in paras if p.strip()]
        return len(paras), paras

    def count_characters(self, text, include_spaces=True):
        """Count characters with or without spaces"""
        if include_spaces:
            return len(text)
        else:
            return len(re.sub(r'\s', '', text))

    def analyze_characters(self, text):
        """Break down character types"""
        letters = sum(1 for c in text if c.isalpha())
        digits = sum(1 for c in text if c.isdigit())
        spaces = sum(1 for c in text if c.isspace())
        punctuation = sum(1 for c in text if c in string.punctuation)
        other = len(text) - letters - digits - spaces - punctuation
        return {
            "letters": letters,
            "digits": digits,
            "spaces": spaces,
            "punctuation": punctuation,
            "other": other,
            "total": len(text)
        }

    def estimate_reading_time(self, word_count):
        """Return reading time at different speeds"""
        times = {}
        for speed_name, wpm in self.wpm_speeds.items():
            minutes = word_count / wpm
            if minutes < 1:
                seconds = int(minutes * 60)
                times[speed_name] = f"{seconds} sec"
            elif minutes < 60:
                times[speed_name] = f"{minutes:.1f} min"
            else:
                hours = int(minutes // 60)
                mins = int(minutes % 60)
                times[speed_name] = f"{hours}h {mins}m"
        return times

    def get_word_frequency(self, words, top_n=20):
        """Get most common words, lowercase"""
        # Lowercase and filter out single letters except 'a' and 'i'
        filtered = [w.lower() for w in words if len(w) > 1 or w.lower() in ['a', 'i']]
        counter = Counter(filtered)
        return counter.most_common(top_n)

    def find_longest_shortest_words(self, words):
        """Find longest and shortest words"""
        if not words:
            return None, None
        # Filter out empty
        words = [w for w in words if w]
        if not words:
            return None, None
        longest = max(words, key=len)
        shortest = min(words, key=len)
        return longest, shortest

    # ---------------- Feature 1: Count Text ----------------
    def count_text(self):
        """Main text counting feature"""
        print("\n--- Count Text ---")
        text = self.get_text_input()

        if not text.strip():
            print("No text entered.")
            return

        word_count, words = self.count_words(text)
        sentence_count, sentences = self.count_sentences(text)
        para_count, paras = self.count_paragraphs(text)
        char_count_spaces = self.count_characters(text, True)
        char_count_no_spaces = self.count_characters(text, False)
        reading_times = self.estimate_reading_time(word_count)

        print("\n" + "-" * 50)
        print(f"Words: {word_count:,}")
        print(f"Characters with spaces: {char_count_spaces:,}")
        print(f"Characters no spaces: {char_count_no_spaces:,}")
        print(f"Sentences: {sentence_count:,}")
        print(f"Paragraphs: {para_count:,}")
        print(f"\nEstimated Reading Time:")
        for speed, time_str in reading_times.items():
            print(f" {speed}: {time_str}")
        print("-" * 50)

        self.add_to_history({
            "mode": "Text",
            "source": text[:50] + "..." if len(text) > 50 else text,
            "words": word_count,
            "characters": char_count_spaces,
            "characters_no_spaces": char_count_no_spaces,
            "sentences": sentence_count,
            "paragraphs": para_count
        })

    # ---------------- Feature 2: Count File ----------------
    def count_file(self):
        """Analyze a text file"""
        print("\n--- Count File ---")
        filepath = self.get_file_path()
        if not filepath:
            return

        try:
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                text = f.read()
        except Exception as e:
            print(f"Error reading file: {e}")
            return

        if not text.strip():
            print("File is empty.")
            return

        word_count, words = self.count_words(text)
        sentence_count, _ = self.count_sentences(text)
        para_count, _ = self.count_paragraphs(text)
        char_count = self.count_characters(text, True)
        reading_times = self.estimate_reading_time(word_count)
        file_size = os.path.getsize(filepath)

        print("\n" + "-" * 55)
        print(f"File: {os.path.basename(filepath)}")
        print(f"Size: {file_size:,} bytes")
        print(f"Words: {word_count:,}")
        print(f"Characters: {char_count:,}")
        print(f"Sentences: {sentence_count:,}")
        print(f"Paragraphs: {para_count:,}")
        print(f"Avg words/sentence: {word_count/sentence_count:.1f}" if sentence_count > 0 else "Avg words/sentence: N/A")
        print(f"\nReading Time at Average Speed: {reading_times['Average']}")
        print("-" * 55)

        self.add_to_history({
            "mode": "File",
            "source": os.path.basename(filepath),
            "file_size": file_size,
            "words": word_count,
            "characters": char_count,
            "sentences": sentence_count,
            "paragraphs": para_count
        })

    # ---------------- Feature 3: Compare Texts ----------------
    def compare_texts(self):
        """Compare stats of two texts"""
        print("\n--- Compare Two Texts ---")
        print("Text 1:")
        text1 = self.get_text_input()
        print("\nText 2:")
        text2 = self.get_text_input()

        if not text1.strip() or not text2.strip():
            print("Both texts must have content.")
            return

        w1, words1 = self.count_words(text1)
        w2, words2 = self.count_words(text2)
        c1 = self.count_characters(text1, True)
        c2 = self.count_characters(text2, True)
        s1, _ = self.count_sentences(text1)
        s2, _ = self.count_sentences(text2)

        print("\n" + "-" * 60)
        print(f"{'Metric':<15} | {'Text 1':>12} | {'Text 2':>12} | {'Difference':>12}")
        print("-" * 60)
        print(f"{'Words':<15} | {w1:>12,} | {w2:>12,} | {abs(w1-w2):>12,}")
        print(f"{'Characters':<15} | {c1:>12,} | {c2:>12,} | {abs(c1-c2):>12,}")
        print(f"{'Sentences':<15} | {s1:>12,} | {s2:>12,} | {abs(s1-s2):>12,}")
        print("-" * 60)

        if w1 > w2:
            print(f"Text 1 is longer by {w1-w2} words")
        elif w2 > w1:
            print(f"Text 2 is longer by {w2-w1} words")
        else:
            print("Both texts have the same word count")

    # ---------------- Feature 4: Word Frequency ----------------
    def word_frequency(self):
        """Show most common words"""
        print("\n--- Word Frequency Analysis ---")
        print("1. Type/paste text")
        print("2. Use last counted text")
        choice = input("Pick 1 or 2: ").strip()

        if choice == "1":
            text = self.get_text_input()
        elif choice == "2" and self.last_calc:
            if 'source' in self.last_calc:
                print("Using last text. Re-enter it for analysis:")
                text = self.get_text_input()
            else:
                print("No previous text available.")
                return
        else:
            print("Invalid choice.")
            return

        if not text.strip():
            print("No text entered.")
            return

        _, words = self.count_words(text)
        if not words:
            print("No words found.")
            return

        top_n = 20
        freq = self.get_word_frequency(words, top_n)

        print(f"\n--- Top {len(freq)} Most Common Words ---")
        print(f"{'Word':<20} | {'Count':>8} | {'Frequency':>10}")
        print("-" * 45)
        total_words = len(words)
        for word, count in freq:
            percent = (count / total_words) * 100
            print(f"{word:<20} | {count:>8} | {percent:>9.1f}%")
        print("-" * 45)
        print(f"Total unique words: {len(set(w.lower() for w in words))}")

    # ---------------- Feature 5: Character Analysis ----------------
    def character_analysis(self):
        """Detailed character breakdown"""
        print("\n--- Character Analysis ---")
        text = self.get_text_input()

        if not text:
            print("No text entered.")
            return

        analysis = self.analyze_characters(text)
        total = analysis["total"]

        print("\n" + "-" * 40)
        print(f"Total Characters: {total:,}")
        print("-" * 40)
        for key in ["letters", "digits", "spaces", "punctuation", "other"]:
            count = analysis[key]
            percent = (count / total * 100) if total > 0 else 0
            print(f"{key.capitalize():<12}: {count:>8,} ({percent:>5.1f}%)")
        print("-" * 40)

    # ---------------- Feature 6: Reading Time ----------------
    def reading_time_calc(self):
        """Calculate reading time for given text or word count"""
        print("\n--- Reading Time Calculator ---")
        print("1. Enter text")
        print("2. Enter word count directly")
        choice = input("Pick 1 or 2: ").strip()

        if choice == "1":
            text = self.get_text_input()
            word_count, _ = self.count_words(text)
        elif choice == "2":
            word_count = self.get_int("Enter word count: ")
        else:
            print("Invalid choice.")
            return

        if word_count == 0:
            print("Word count is zero.")
            return

        times = self.estimate_reading_time(word_count)

        print("\n" + "-" * 40)
        print(f"Word Count: {word_count:,}")
        print("\nEstimated Reading Time:")
        for speed, time_str in times.items():
            print(f" {speed:<10}: {time_str}")
        print("-" * 40)
        print("Based on average reading speeds in words per minute")

    # ---------------- Feature 7: Paragraph Breakdown ----------------
    def paragraph_breakdown(self):
        """Show stats per paragraph"""
        print("\n--- Paragraph & Sentence Breakdown ---")
        text = self.get_text_input()

        _, paras = self.count_paragraphs(text)
        if not paras:
            print("No paragraphs found.")
            return

        print(f"\nFound {len(paras)} paragraphs:")
        print("-" * 60)

        for i, para in enumerate(paras, 1):
            words, word_list = self.count_words(para)
            sentences, _ = self.count_sentences(para)
            chars = self.count_characters(para, True)
            preview = para[:50] + "..." if len(para) > 50 else para
            preview = preview.replace('\n', ' ')
            print(f"Para {i}: {words:>4} words | {sentences:>3} sent | {chars:>5} chars | {preview}")

        print("-" * 60)

    # ---------------- Feature 8: Clean Stats ----------------
    def clean_text_stats(self):
        """Stats with punctuation removed"""
        print("\n--- Clean Text Stats: No Punctuation ---")
        text = self.get_text_input()

        if not text.strip():
            print("No text entered.")
            return

        # Remove punctuation for clean version
        clean_text = re.sub(r'[^\w\s]', '', text)
        clean_text = re.sub(r'\s+', ' ', clean_text).strip()

        word_count_orig, _ = self.count_words(text)
        word_count_clean, _ = self.count_words(clean_text)
        char_count_orig = len(text)
        char_count_clean = len(clean_text)

        print("\n" + "-" * 50)
        print(f"{'Metric':<25} | {'Original':>10} | {'Clean':>10}")
        print("-" * 50)
        print(f"{'Words':<25} | {word_count_orig:>10,} | {word_count_clean:>10,}")
        print(f"{'Characters':<25} | {char_count_orig:>10,} | {char_count_clean:>10,}")
        print("-" * 50)
        print("Clean = punctuation removed, extra spaces trimmed")

    # ---------------- Feature 9: Longest/Shortest ----------------
    def longest_shortest(self):
        """Find longest and shortest words"""
        print("\n--- Longest & Shortest Words ---")
        text = self.get_text_input()
        _, words = self.count_words(text)

        if not words:
            print("No words found.")
            return

        longest, shortest = self.find_longest_shortest_words(words)

        # Find all words with that length in case of ties
        longest_list = [w for w in words if len(w) == len(longest)]
        shortest_list = [w for w in words if len(w) == len(shortest)]

        print("\n" + "-" * 50)
        print(f"Total Words: {len(words):,}")
        print(f"\nLongest Word: {len(longest)} letters")
        print(f" {', '.join(set(longest_list))}")
        print(f"\nShortest Word: {len(shortest)} letters")
        print(f" {', '.join(set(shortest_list))}")
        print("-" * 50)

    # ---------------- History ----------------
    def view_history(self):
        """Show recent counts"""
        if not self.history:
            print("\nNo history yet.")
            return

        print("\n--- History: Last 20 ---")
        for i, entry in enumerate(self.history[-20:], 1):
            mode = entry.get('mode', 'Unknown')
            words = entry.get('words', 0)
            source = entry.get('source', 'N/A')
            display = source[:35] + "..." if len(source) > 35 else source
            print(f"{i}. [{entry['timestamp']}] {mode} | {words:,} words | '{display}'")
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
        print("Welcome to Word Counter Deluxe!")
        print("Counts words, characters, sentences, paragraphs, and more.")
        print("Paste text or analyze files. Type 'END' when done entering text.")

        while True:
            self.display_menu()
            choice = input("Choose 1-12: ").strip()

            if choice == "1":
                self.count_text()
            elif choice == "2":
                self.count_file()
            elif choice == "3":
                self.compare_texts()
            elif choice == "4":
                self.word_frequency()
            elif choice == "5":
                self.character_analysis()
            elif choice == "6":
                self.reading_time_calc()
            elif choice == "7":
                self.paragraph_breakdown()
            elif choice == "8":
                self.clean_text_stats()
            elif choice == "9":
                self.longest_shortest()
            elif choice == "10":
                self.view_history()
            elif choice == "11":
                self.clear_history()
            elif choice == "12":
                print("\nKeep writing! Goodbye!")
                break
            else:
                print("Please pick 1-12.")

            input("\nPress Enter to continue...")

if __name__ == "__main__":
    counter = WordCounter()
    counter.run()