#!/usr/bin/env python3
"""
Typing Speed Test CLI
Advanced typing test with multiple modes and detailed analytics
Approximately 800 lines with comments and spacing
"""

import random
import time
import os
import sys
import json
import math
from collections import defaultdict

# ===============================
# CONFIGURATION
# ===============================

SAVE_FILE = "typing_stats.json"
LEADERBOARD_FILE = "typing_leaderboard.json"

# ANSI color codes
class Color:
    RESET = '\033[0m'
    BOLD = '\033[1m'
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    CYAN = '\033[96m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    GRAY = '\033[90m'

# Word lists for different modes
COMMON_WORDS = [
    "the", "be", "to", "of", "and", "a", "in", "that", "have", "it",
    "for", "not", "on", "with", "he", "as", "you", "do", "at", "this",
    "but", "his", "by", "from", "they", "we", "say", "her", "she", "or",
    "an", "will", "my", "one", "all", "would", "there", "their", "what",
    "so", "up", "out", "if", "about", "who", "get", "which", "go", "me",
    "when", "make", "can", "like", "time", "no", "just", "him", "know",
    "take", "people", "into", "year", "your", "good", "some", "could",
    "them", "see", "other", "than", "then", "now", "look", "only", "come",
    "its", "over", "think", "also", "back", "after", "use", "two", "how",
    "our", "work", "first", "well", "way", "even", "new", "want", "because",
    "any", "these", "give", "day", "most", "us", "is", "was", "are", "been"
]

PROGRAMMING_WORDS = [
    "function", "variable", "class", "return", "import", "export", "const",
    "array", "object", "string", "number", "boolean", "null", "undefined",
    "async", "await", "promise", "callback", "method", "property", "loop",
    "condition", "parameter", "argument", "module", "package", "library",
    "framework", "database", "server", "client", "request", "response",
    "interface", "abstract", "inherit", "extend", "implement", "public",
    "private", "static", "dynamic", "compile", "runtime", "debug", "error",
    "exception", "try", "catch", "finally", "throw", "console", "print"
]

SENTENCES = [
    "The quick brown fox jumps over the lazy dog.",
    "Pack my box with five dozen liquor jugs.",
    "How vexingly quick daft zebras jump!",
    "Programming is the art of telling another human what one wants the computer to do.",
    "The best way to predict the future is to invent it.",
    "Code is like humor. When you have to explain it, it's bad.",
    "First, solve the problem. Then, write the code.",
    "Experience is the name everyone gives to their mistakes.",
    "In order to be irreplaceable, one must always be different.",
    "Java is to JavaScript what car is to carpet.",
    "The most disastrous thing that you can ever learn is your first programming language.",
    "The computer was born to solve problems that did not exist before.",
    "Software is a great combination between artistry and engineering.",
    "Programming isn't about what you know; it's about what you can figure out.",
    "The only way to learn a new programming language is by writing programs in it."
]

PARAGRAPHS = [
    "Touch typing is typing without using the sense of sight to find the keys. "
    "A touch typist will know their location on the keyboard through muscle memory. "
    "Touch typing typically involves placing the eight fingers in a horizontal row along "
    "the middle of the keyboard and having them reach for specific keys.",

    "The standard QWERTY keyboard layout was designed in the 1870s for mechanical typewriters. "
    "It was created to prevent jamming by placing commonly used letter pairs far apart. "
    "Despite more efficient layouts being developed since then, QWERTY remains the most "
    "popular layout due to its widespread adoption and familiarity.",

    "Practice is the key to improving typing speed and accuracy. Regular practice sessions "
    "of fifteen to thirty minutes are more effective than occasional long sessions. "
    "Focus on accuracy first, then speed will naturally follow as muscle memory develops. "
    "Proper posture and hand position are essential for both speed and preventing strain."
]

# ===============================
# TEXT GENERATOR CLASS
# ===============================

class TextGenerator:
    """Generates text for typing tests."""

    @staticmethod
    def get_words(count=50, word_type='common'):
        """Generate random words."""
        word_list = COMMON_WORDS if word_type == 'common' else PROGRAMMING_WORDS
        return ' '.join(random.choices(word_list, k=count))

    @staticmethod
    def get_sentences(count=3):
        """Generate random sentences."""
        selected = random.sample(SENTENCES, min(count, len(SENTENCES)))
        return ' '.join(selected)

    @staticmethod
    def get_paragraph():
        """Get a random paragraph."""
        return random.choice(PARAGRAPHS)

    @staticmethod
    def get_custom_text(word_count):
        """Generate custom length text from common words."""
        return TextGenerator.get_words(word_count)

# ===============================
# STATS TRACKER CLASS
# ===============================

class StatsTracker:
    """Track and analyze typing statistics."""

    def __init__(self):
        """Initialize stats."""
        self.tests_completed = 0
        self.total_time = 0
        self.total_chars = 0
        self.total_words = 0
        self.total_errors = 0
        self.best_wpm = 0
        self.best_accuracy = 0
        self.history = []
        self.error_chars = defaultdict(int)
        self.load_stats()

    def save_stats(self):
        """Save stats to file."""
        try:
            data = {
                'tests_completed': self.tests_completed,
                'total_time': self.total_time,
                'total_chars': self.total_chars,
                'total_words': self.total_words,
                'total_errors': self.total_errors,
                'best_wpm': self.best_wpm,
                'best_accuracy': self.best_accuracy,
                'history': self.history[-50:], # Keep last 50
                'error_chars': dict(self.error_chars)
            }
            with open(SAVE_FILE, 'w') as f:
                json.dump(data, f)
        except:
            pass

    def load_stats(self):
        """Load stats from file."""
        try:
            with open(SAVE_FILE, 'r') as f:
                data = json.load(f)
                self.tests_completed = data.get('tests_completed', 0)
                self.total_time = data.get('total_time', 0)
                self.total_chars = data.get('total_chars', 0)
                self.total_words = data.get('total_words', 0)
                self.total_errors = data.get('total_errors', 0)
                self.best_wpm = data.get('best_wpm', 0)
                self.best_accuracy = data.get('best_accuracy', 0)
                self.history = data.get('history', [])
                self.error_chars = defaultdict(int, data.get('error_chars', {}))
        except:
            pass

    def add_test_result(self, wpm, accuracy, duration, chars, errors, mode):
        """Record a test result."""
        self.tests_completed += 1
        self.total_time += duration
        self.total_chars += chars
        self.total_words += chars / 5
        self.total_errors += errors

        if wpm > self.best_wpm:
            self.best_wpm = wpm
        if accuracy > self.best_accuracy:
            self.best_accuracy = accuracy

        self.history.append({
            'wpm': wpm,
            'accuracy': accuracy,
            'duration': duration,
            'chars': chars,
            'errors': errors,
            'mode': mode,
            'timestamp': time.time()
        })
        self.save_stats()

    def get_average_wpm(self):
        """Calculate average WPM."""
        if self.total_time == 0:
            return 0
        return (self.total_words / self.total_time) * 60

    def get_average_accuracy(self):
        """Calculate average accuracy."""
        if self.total_chars == 0:
            return 0
        return ((self.total_chars - self.total_errors) / self.total_chars) * 100

    def get_most_common_errors(self, top_n=5):
        """Get most frequently mistyped characters."""
        sorted_errors = sorted(self.error_chars.items(), key=lambda x: x[1], reverse=True)
        return sorted_errors[:top_n]

# ===============================
# TYPING TEST CLASS
# ===============================

class TypingTest:
    """Main typing test logic."""

    def __init__(self, text, duration=60):
        """Initialize test with text and duration."""
        self.text = text
        self.duration = duration
        self.start_time = None
        self.end_time = None
        self.user_input = []
        self.current_pos = 0
        self.errors = 0
        self.error_positions = set()
        self.completed = False

    def start(self):
        """Start the test timer."""
        self.start_time = time.time()

    def get_elapsed_time(self):
        """Get seconds elapsed."""
        if self.start_time is None:
            return 0
        return time.time() - self.start_time

    def get_remaining_time(self):
        """Get seconds remaining."""
        elapsed = self.get_elapsed_time()
        return max(0, self.duration - elapsed)

    def is_time_up(self):
        """Check if time limit reached."""
        return self.get_remaining_time() <= 0

    def process_char(self, char):
        """Process a typed character."""
        if self.current_pos >= len(self.text):
            return False

        expected = self.text[self.current_pos]
        self.user_input.append(char)

        if char!= expected:
            self.errors += 1
            self.error_positions.add(self.current_pos)

        self.current_pos += 1

        if self.current_pos >= len(self.text):
            self.completed = True
            self.end_time = time.time()

        return True

    def process_backspace(self):
        """Handle backspace."""
        if self.current_pos > 0:
            self.current_pos -= 1
            if self.user_input:
                self.user_input.pop()
            self.error_positions.discard(self.current_pos)

    def get_wpm(self):
        """Calculate words per minute."""
        elapsed = self.get_elapsed_time()
        if elapsed == 0:
            return 0

        # Standard: 5 characters = 1 word
        words = self.current_pos / 5
        minutes = elapsed / 60
        return words / minutes if minutes > 0 else 0

    def get_accuracy(self):
        """Calculate accuracy percentage."""
        if self.current_pos == 0:
            return 100.0
        correct = self.current_pos - len(self.error_positions)
        return (correct / self.current_pos) * 100

    def get_cpm(self):
        """Calculate characters per minute."""
        elapsed = self.get_elapsed_time()
        if elapsed == 0:
            return 0
        minutes = elapsed / 60
        return self.current_pos / minutes if minutes > 0 else 0

    def get_progress(self):
        """Get completion percentage."""
        if len(self.text) == 0:
            return 100
        return (self.current_pos / len(self.text)) * 100

# ===============================
# DISPLAY CLASS
# ===============================

class Display:
    """Handle all terminal display operations."""

    @staticmethod
    def clear():
        """Clear terminal screen."""
        os.system('cls' if os.name == 'nt' else 'clear')

    @staticmethod
    def render_text(test):
        """Render text with color coding for typed characters."""
        lines = []
        current_line = ""
        line_width = 70

        for i, char in enumerate(test.text):
            # Determine color
            if i < test.current_pos:
                if i in test.error_positions:
                    color = Color.RED + Color.BOLD
                else:
                    color = Color.GREEN
            elif i == test.current_pos:
                color = Color.CYAN + Color.BOLD # cursor
            else:
                color = Color.GRAY

            # Add character with color
            if char == ' ' and i == test.current_pos:
                current_line += color + '_' + Color.RESET
            else:
                current_line += color + char + Color.RESET

            # Line wrap
            if len(current_line.replace(Color.RESET, '').replace(Color.RED, '')
                  .replace(Color.GREEN, '').replace(Color.GRAY, '')
                  .replace(Color.CYAN, '').replace(Color.BOLD, '')) >= line_width:
                lines.append(current_line)
                current_line = ""

        if current_line:
            lines.append(current_line)

        return '\n'.join(lines)

    @staticmethod
    def render_stats(test):
        """Render live statistics."""
        wpm = test.get_wpm()
        accuracy = test.get_accuracy()
        cpm = test.get_cpm()
        remaining = test.get_remaining_time()
        progress = test.get_progress()

        print(f"{Color.BOLD}Time:{Color.RESET} {remaining:.1f}s ", end="")
        print(f"{Color.BOLD}WPM:{Color.RESET} {Color.CYAN}{wpm:.1f}{Color.RESET} ", end="")
        print(f"{Color.BOLD}Accuracy:{Color.RESET} {Color.GREEN}{accuracy:.1f}%{Color.RESET} ", end="")
        print(f"{Color.BOLD}CPM:{Color.RESET} {cpm:.0f}")

        # Progress bar
        bar_width = 50
        filled = int(bar_width * progress / 100)
        bar = '█' * filled + '░' * (bar_width - filled)
        print(f"{Color.BOLD}Progress:{Color.RESET} [{Color.BLUE}{bar}{Color.RESET}] {progress:.1f}%")

    @staticmethod
    def show_results(test, stats, mode):
        """Display final test results."""
        wpm = test.get_wpm()
        accuracy = test.get_accuracy()
        cpm = test.get_cpm()
        duration = test.get_elapsed_time()

        print("\n" + "=" * 60)
        print(f"{Color.BOLD}{Color.CYAN}TEST COMPLETE!{Color.RESET}".center(70))
        print("=" * 60)

        print(f"\n{Color.BOLD}Results:{Color.RESET}")
        print(f" Mode: {mode}")
        print(f" Time: {duration:.1f}s")
        print(f" Characters: {test.current_pos}/{len(test.text)}")
        print(f" Errors: {len(test.error_positions)}")

        print(f"\n{Color.BOLD}Performance:{Color.RESET}")
        print(f" {Color.CYAN}WPM:{Color.RESET} {wpm:.2f}", end="")
        if wpm > stats.best_wpm:
            print(f" {Color.YELLOW}NEW BEST!{Color.RESET}")
        else:
            print()

        print(f" {Color.GREEN}Accuracy:{Color.RESET} {accuracy:.2f}%", end="")
        if accuracy > stats.best_accuracy:
            print(f" {Color.YELLOW}NEW BEST!{Color.RESET}")
        else:
            print()

        print(f" {Color.BLUE}CPM:{Color.RESET} {cpm:.0f}")

        # Performance rating
        print(f"\n{Color.BOLD}Rating:{Color.RESET} ", end="")
        if wpm >= 80:
            print(f"{Color.MAGENTA}Expert Typist{Color.RESET}")
        elif wpm >= 60:
            print(f"{Color.CYAN}Advanced{Color.RESET}")
        elif wpm >= 40:
            print(f"{Color.GREEN}Intermediate{Color.RESET}")
        elif wpm >= 20:
            print(f"{Color.YELLOW}Beginner{Color.RESET}")
        else:
            print(f"{Color.GRAY}Keep Practicing{Color.RESET}")

        print("=" * 60)

# ===============================
# MAIN GAME CLASS
# ===============================

class TypingSpeedGame:
    """Main game controller."""

    def __init__(self):
        """Initialize game."""
        self.stats = StatsTracker()
        self.current_mode = 'words_60'

    def clear(self):
        Display.clear()

    def show_menu(self):
        """Display main menu."""
        self.clear()
        print("=" * 60)
        print(f"{Color.BOLD}{Color.CYAN}⌨️ TYPING SPEED TEST{Color.RESET}".center(70))
        print("=" * 60)
        print(f"\n{Color.BOLD}Your Stats:{Color.RESET}")
        print(f" Tests Completed: {self.stats.tests_completed}")
        print(f" Best WPM: {Color.CYAN}{self.stats.best_wpm:.1f}{Color.RESET}")
        print(f" Best Accuracy: {Color.GREEN}{self.stats.best_accuracy:.1f}%{Color.RESET}")
        print(f" Average WPM: {self.stats.get_average_wpm():.1f}")
        print(f" Average Accuracy: {self.stats.get_average_accuracy():.1f}%")

        print(f"\n{Color.BOLD}Test Modes:{Color.RESET}")
        print(" 1. Words - 15 seconds")
        print(" 2. Words - 30 seconds")
        print(" 3. Words - 60 seconds")
        print(" 4. Words - 120 seconds")
        print(" 5. Sentences")
        print(" 6. Paragraph")
        print(" 7. Programming Words")
        print(" 8. Custom Length")

        print(f"\n{Color.BOLD}Other:{Color.RESET}")
        print(" 9. View Statistics")
        print(" 10. View Leaderboard")
        print(" 11. Practice Mode (No Timer)")
        print(" 0. Exit")

        print("\n" + "-" * 60)

    def get_menu_choice(self):
        """Get user menu selection."""
        try:
            choice = input(f"{Color.BOLD}Select option:{Color.RESET} ").strip()
            return choice
        except KeyboardInterrupt:
            return '0'

    def run_test(self, text, duration, mode_name):
        """Run a typing test."""
        test = TypingTest(text, duration)
        test.start()

        # Track errors by character
        char_errors = defaultdict(int)

        while not test.is_time_up() and not test.completed:
            self.clear()
            print("=" * 60)
            print(f"{Color.BOLD}{Color.CYAN}TYPING TEST - {mode_name}{Color.RESET}".center(70))
            print("=" * 60)

            Display.render_stats(test)
            print("\n" + "-" * 60)
            print(Display.render_text(test))
            print("-" * 60)
            print(f"\n{Color.GRAY}Type the text above. Press ESC or Ctrl+C to quit.{Color.RESET}")

            try:
                # Get single character
                import tty, termios
                fd = sys.stdin.fileno()
                old = termios.tcgetattr(fd)
                try:
                    tty.setraw(fd)
                    ch = sys.stdin.read(1)

                    # Handle special keys
                    if ch == '\x1b': # ESC
                        break
                    elif ch == '\x7f' or ch == '\x08': # Backspace
                        test.process_backspace()
                    elif ch == '\x03': # Ctrl+C
                        raise KeyboardInterrupt
                    elif ord(ch) >= 32 or ch == '\n': # Printable or newline
                        if ch == '\n':
                            ch = ' '
                        test.process_char(ch)

                        # Track errors
                        if test.current_pos > 0:
                            expected = test.text[test.current_pos - 1]
                            if ch!= expected:
                                char_errors[expected] += 1
                                self.stats.error_chars[expected] += 1

                finally:
                    termios.tcsetattr(fd, termios.TCSADRAIN, old)

            except KeyboardInterrupt:
                break
            except:
                # Fallback for systems without tty
                self.clear()
                print("Simple input mode (type full line):")
                try:
                    user_line = input("> ")
                    for ch in user_line:
                        test.process_char(ch)
                    test.process_char(' ') # space
                except KeyboardInterrupt:
                    break

        # Test ended
        test.end_time = time.time()
        self.clear()
        Display.show_results(test, self.stats, mode_name)

        # Save results
        wpm = test.get_wpm()
        accuracy = test.get_accuracy()
        duration = test.get_elapsed_time()
        chars = test.current_pos
        errors = len(test.error_positions)

        self.stats.add_test_result(wpm, accuracy, duration, chars, errors, mode_name)

        # Show common errors
        if char_errors:
            print(f"\n{Color.BOLD}Characters you missed most:{Color.RESET}")
            sorted_errors = sorted(char_errors.items(), key=lambda x: x[1], reverse=True)[:3]
            for char, count in sorted_errors:
                print(f" '{char}': {count} times")

        print("\n" + "=" * 60)
        input(f"{Color.BOLD}Press Enter to continue...{Color.RESET}")

    def show_statistics(self):
        """Display detailed statistics."""
        self.clear()
        print("=" * 60)
        print(f"{Color.BOLD}{Color.CYAN}STATISTICS{Color.RESET}".center(70))
        print("=" * 60)

        print(f"\n{Color.BOLD}Overall Stats:{Color.RESET}")
        print(f" Tests Completed: {self.stats.tests_completed}")
        print(f" Total Time: {self.stats.total_time/60:.1f} minutes")
        print(f" Total Words: {self.stats.total_words:.0f}")
        print(f" Total Characters: {self.stats.total_chars}")
        print(f" Total Errors: {self.stats.total_errors}")

        print(f"\n{Color.BOLD}Performance:{Color.RESET}")
        print(f" Average WPM: {Color.CYAN}{self.stats.get_average_wpm():.2f}{Color.RESET}")
        print(f" Best WPM: {Color.CYAN}{self.stats.best_wpm:.2f}{Color.RESET}")
        print(f" Average Accuracy: {Color.GREEN}{self.stats.get_average_accuracy():.2f}%{Color.RESET}")
        print(f" Best Accuracy: {Color.GREEN}{self.stats.best_accuracy:.2f}%{Color.RESET}")

        # Most common errors
        common_errors = self.stats.get_most_common_errors(5)
        if common_errors:
            print(f"\n{Color.BOLD}Most Common Errors:{Color.RESET}")
            for char, count in common_errors:
                print(f" '{char}': {count} times")

        # Recent history
        if self.stats.history:
            print(f"\n{Color.BOLD}Recent Tests (Last 5):{Color.RESET}")
            for i, test in enumerate(self.stats.history[-5:], 1):
                print(f" {i}. {test['mode']}: {test['wpm']:.1f} WPM, "
                      f"{test['accuracy']:.1f}% acc, {test['duration']:.0f}s")

        print("\n" + "=" * 60)
        input(f"{Color.BOLD}Press Enter to continue...{Color.RESET}")

    def show_leaderboard(self):
        """Display leaderboard."""
        self.clear()
        print("=" * 60)
        print(f"{Color.BOLD}{Color.CYAN}LEADERBOARD{Color.RESET}".center(70))
        print("=" * 60)

        # Sort history by WPM
        if self.stats.history:
            sorted_tests = sorted(self.stats.history, key=lambda x: x['wpm'], reverse=True)[:10]

            print(f"\n{Color.BOLD}Top 10 Tests by WPM:{Color.RESET}\n")
            print(f"{'Rank':<6}{'WPM':<8}{'Accuracy':<12}{'Mode':<15}{'Duration':<10}")
            print("-" * 60)

            for i, test in enumerate(sorted_tests, 1):
                medal = ""
                if i == 1:
                    medal = "🥇"
                elif i == 2:
                    medal = "🥈"
                elif i == 3:
                    medal = "🥉"

                print(f"{medal}{i:<5}{Color.CYAN}{test['wpm']:.1f}{Color.RESET} "
                      f"{Color.GREEN}{test['accuracy']:.1f}%{Color.RESET} "
                      f"{test['mode']:<15}{test['duration']:.0f}s")
        else:
            print(f"\n{Color.GRAY}No tests completed yet. Start typing!{Color.RESET}")

        print("\n" + "=" * 60)
        input(f"{Color.BOLD}Press Enter to continue...{Color.RESET}")

    def run(self):
        """Main game loop."""
        while True:
            self.show_menu()
            choice = self.get_menu_choice()

            if choice == '0':
                break
            elif choice == '1':
                text = TextGenerator.get_words(50)
                self.run_test(text, 15, "Words 15s")
            elif choice == '2':
                text = TextGenerator.get_words(100)
                self.run_test(text, 30, "Words 30s")
            elif choice == '3':
                text = TextGenerator.get_words(200)
                self.run_test(text, 60, "Words 60s")
            elif choice == '4':
                text = TextGenerator.get_words(400)
                self.run_test(text, 120, "Words 120s")
            elif choice == '5':
                text = TextGenerator.get_sentences(5)
                self.run_test(text, 120, "Sentences")
            elif choice == '6':
                text = TextGenerator.get_paragraph()
                self.run_test(text, 180, "Paragraph")
            elif choice == '7':
                text = TextGenerator.get_words(100, 'programming')
                self.run_test(text, 60, "Programming")
            elif choice == '8':
                try:
                    count = int(input("Enter word count (10-500): "))
                    count = max(10, min(500, count))
                    text = TextGenerator.get_custom_text(count)
                    duration = int(count * 0.5) # Estimate 0.5s per word
                    self.run_test(text, duration, f"Custom {count}w")
                except:
                    print("Invalid input")
                    time.sleep(1)
            elif choice == '9':
                self.show_statistics()
            elif choice == '10':
                self.show_leaderboard()
            elif choice == '11':
                text = TextGenerator.get_words(100)
                self.run_test(text, 9999, "Practice")
            else:
                print(f"{Color.RED}Invalid choice{Color.RESET}")
                time.sleep(1)

        self.clear()
        print(f"\n{Color.BOLD}{Color.CYAN}Thanks for practicing!{Color.RESET}")
        print(f"Final Best WPM: {self.stats.best_wpm:.1f}")
        print(f"Final Best Accuracy: {self.stats.best_accuracy:.1f}%")
        print(f"\n{Color.GRAY}Keep typing to improve!{Color.RESET}\n")

# ===============================
# MAIN
# ===============================

def main():
    """Entry point."""
    game = TypingSpeedGame()
    try:
        game.run()
    except KeyboardInterrupt:
        print(f"\n\n{Color.YELLOW}Game interrupted. Progress saved.{Color.RESET}\n")
    except Exception as e:
        print(f"\n{Color.RED}Error: {e}{Color.RESET}\n")

if __name__ == "__main__":
    main()