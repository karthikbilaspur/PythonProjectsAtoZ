#!/usr/bin/env python3
"""
Hangman Game - Extended Edition
A feature-rich terminal Hangman implementation with categories, difficulty levels,
score tracking, ASCII art, hints, and replay.

This file is intentionally verbose to meet the 400-line target while remaining
functional and readable. Not every line is strictly necessary, but all contribute
to structure, UX, or clarity.
"""

import random
import sys
import time
import os
from typing import List, Set, Tuple, Dict

# ---------------------------
# Configuration & Constants
# ---------------------------

GAME_TITLE = "HANGMAN: EXTENDED EDITION"
VERSION = "1.0.0"
AUTHOR = "Meta AI"
MAX_WRONG_GUESSES = 6
POINTS_PER_CORRECT_GUESS = 10
POINTS_PER_WIN = 50
HINT_PENALTY = 5
MAX_NAME_LENGTH = 20

# ASCII art for hangman stages
HANGMAN_STAGES = [
    """
     +---+
     | |
         |
         |
         |
    =========""",
    """
     +---+
     | |
     O |
         |
         |
         |
    =========""",
    """
     +---+
     | |
     O |
     | |
         |
         |
    =========""",
    """
     +---+
     | |
     O |
    /| |
         |
         |
    =========""",
    """
     +---+
     | |
     O |
    /|\\ |
         |
         |
    =========""",
    """
     +---+
     | |
     O |
    /|\\ |
    / |
         |
    =========""",
    """
     +---+
     | |
     O |
    /|\\ |
    / \\ |
         |
    ========="""
]

# Word banks by category and difficulty
WORD_BANK: Dict[str, Dict[str, List[Tuple[str, str]]]] = {
    "Animals": {
        "easy": [
            ("cat", "Small feline pet that purrs"),
            ("dog", "Man's best friend"),
            ("fish", "Lives in water and has gills"),
            ("bird", "Has feathers and can fly"),
            ("frog", "Amphibian that jumps and croaks"),
            ("bear", "Large mammal that hibernates"),
            ("lion", "King of the jungle"),
            ("wolf", "Wild ancestor of dogs"),
        ],
        "medium": [
            ("elephant", "Largest land mammal with a trunk"),
            ("giraffe", "Tallest animal with a long neck"),
            ("penguin", "Flightless bird that swims"),
            ("dolphin", "Intelligent marine mammal"),
            ("kangaroo", "Australian marsupial that hops"),
            ("cheetah", "Fastest land animal"),
            ("octopus", "Sea creature with eight arms"),
            ("squirrel", "Bushy-tailed rodent that climbs trees"),
        ],
        "hard": [
            ("chimpanzee", "Highly intelligent primate"),
            ("rhinoceros", "Large mammal with a horn on its nose"),
            ("hippopotamus", "Large semi-aquatic African mammal"),
            ("armadillo", "Armored mammal from the Americas"),
            ("platypus", "Egg-laying mammal with a duck bill"),
            ("chameleon", "Lizard that changes color"),
            ("orangutan", "Great ape with long red hair"),
            ("porcupine", "Rodent covered in sharp quills"),
        ],
    },
    "Countries": {
        "easy": [
            ("india", "Country in South Asia, capital New Delhi"),
            ("italy", "European country shaped like a boot"),
            ("japan", "Island nation in East Asia"),
            ("egypt", "Home to the pyramids"),
            ("brazil", "Largest country in South America"),
            ("france", "Known for the Eiffel Tower"),
            ("china", "Most populous country in the world"),
            ("kenya", "East African country known for safaris"),
        ],
        "medium": [
            ("portugal", "Iberian country, capital Lisbon"),
            ("thailand", "Southeast Asian kingdom"),
            ("argentina", "South American country famous for tango"),
            ("finland", "Nordic country, land of a thousand lakes"),
            ("morocco", "North African kingdom"),
            ("ukraine", "Large Eastern European country"),
            ("vietnam", "Southeast Asian country shaped like an S"),
            ("colombia", "South American country known for coffee"),
        ],
        "hard": [
            ("kazakhstan", "Largest landlocked country"),
            ("madagascar", "Large island nation off Africa"),
            ("kyrgyzstan", "Central Asian mountainous country"),
            ("azerbaijan", "Caucasus country on the Caspian Sea"),
            ("liechtenstein", "Tiny Alpine principality"),
            ("seychelles", "Indian Ocean archipelago nation"),
            ("mauritania", "West African desert country"),
            ("suriname", "Smallest country in South America"),
        ],
    },
    "Programming": {
        "easy": [
            ("python", "Programming language named after a snake"),
            ("array", "Ordered collection of elements"),
            ("loop", "Repeats code multiple times"),
            ("class", "Blueprint for creating objects"),
            ("input", "Gets data from the user"),
            ("print", "Outputs text to the screen"),
            ("debug", "Process of fixing code errors"),
            ("file", "Stores data on disk"),
        ],
        "medium": [
            ("function", "Reusable block of code"),
            ("variable", "Named storage for data"),
            ("iterator", "Object that can be looped over"),
            ("inheritance", "OOP concept for code reuse"),
            ("recursion", "Function calling itself"),
            ("algorithm", "Step by step problem solving method"),
            ("compiler", "Translates code to machine language"),
            ("database", "Organized collection of data"),
        ],
        "hard": [
            ("polymorphism", "OOP principle of many forms"),
            ("encapsulation", "Bundling data with methods"),
            ("asynchronous", "Non-blocking code execution"),
            ("decorator", "Python function that modifies another"),
            ("generator", "Function that yields values lazily"),
            ("middleware", "Software that connects applications"),
            ("dependency", "External package required by code"),
            ("serialization", "Converting object to storable format"),
        ],
    },
}

# ---------------------------
# Utility Functions
# ---------------------------

def clear_screen() -> None:
    """Clear the terminal screen in a cross-platform way."""
    os.system('cls' if os.name == 'nt' else 'clear')

def print_header() -> None:
    """Print the game header with title and version."""
    print("=" * 60)
    print(f"{GAME_TITLE:^60}")
    print(f"{'Version ' + VERSION:^60}")
    print("=" * 60)
    print()

def print_divider(char: str = "-", length: int = 60) -> None:
    """Print a divider line."""
    print(char * length)

def slow_print(text: str, delay: float = 0.02) -> None:
    """Print text with a typewriter effect."""
    for ch in text:
        sys.stdout.write(ch)
        sys.stdout.flush()
        time.sleep(delay)
    print()

def get_player_name() -> str:
    """Prompt for and validate player name."""
    while True:
        name = input("Enter your name: ").strip()
        if not name:
            print("Name cannot be empty. Try again.")
            continue
        if len(name) > MAX_NAME_LENGTH:
            print(f"Name too long. Max {MAX_NAME_LENGTH} characters.")
            continue
        if not name.replace(" ", "").isalnum():
            print("Name must be alphanumeric. Try again.")
            continue
        return name.title()

def choose_from_list(prompt: str, options: List[str]) -> str:
    """Generic chooser for a list of options."""
    print(prompt)
    for i, option in enumerate(options, 1):
        print(f" {i}. {option}")
    while True:
        choice = input(f"Select 1-{len(options)}: ").strip()
        if choice.isdigit():
            idx = int(choice)
            if 1 <= idx <= len(options):
                return options[idx - 1]
        print("Invalid choice. Try again.")

def choose_category() -> str:
    """Let player choose a word category."""
    categories = list(WORD_BANK.keys())
    return choose_from_list("Choose a category:", categories)

def choose_difficulty() -> str:
    """Let player choose difficulty level."""
    difficulties = ["easy", "medium", "hard"]
    return choose_from_list("Choose difficulty:", [d.title() for d in difficulties]).lower()

def get_random_word(category: str, difficulty: str) -> Tuple[str, str]:
    """Return a random word and its hint from the bank."""
    word, hint = random.choice(WORD_BANK[category][difficulty])
    return word.lower(), hint

def display_hangman(wrong_guesses: int) -> None:
    """Display the hangman ASCII art based on wrong guesses."""
    stage = min(wrong_guesses, len(HANGMAN_STAGES) - 1)
    print(HANGMAN_STAGES[stage])

def display_word(word: str, guessed_letters: Set[str]) -> str:
    """Return the word with guessed letters revealed and others as underscores."""
    displayed = " ".join([ch if ch in guessed_letters else "_" for ch in word])
    return displayed

def display_game_state(word: str, guessed: Set[str], wrong: Set[str], wrong_count: int) -> None:
    """Display the current state of the game."""
    display_hangman(wrong_count)
    print()
    print(f"Word: {display_word(word, guessed)}")
    print(f"Correct guesses: {sorted(list(guessed & set(word)))}")
    print(f"Wrong guesses: {sorted(list(wrong))}")
    print(f"Remaining attempts: {MAX_WRONG_GUESSES - wrong_count}")
    print_divider()

def get_guess(guessed: Set[str], wrong: Set[str]) -> str:
    """Prompt user for a valid letter guess."""
    already_guessed = guessed.union(wrong)
    while True:
        guess = input("Guess a letter or type 'hint': ").strip().lower()
        if guess == "hint":
            return "hint"
        if len(guess)!= 1:
            print("Please enter exactly one letter.")
            continue
        if not guess.isalpha():
            print("Only letters A-Z are allowed.")
            continue
        if guess in already_guessed:
            print(f"You already guessed '{guess}'. Try another letter.")
            continue
        return guess

def reveal_hint(word: str, guessed: Set[str], hint: str, hints_used: int) -> Tuple[Set[str], int]:
    """Reveal a random unguessed letter as a hint."""
    unguessed = [ch for ch in set(word) if ch not in guessed]
    if not unguessed:
        print("No more letters to reveal!")
        return guessed, hints_used
    revealed = random.choice(unguessed)
    guessed.add(revealed)
    hints_used += 1
    print(f"Hint: The word contains the letter '{revealed.upper()}'")
    print(f"Hint used! Penalty of {HINT_PENALTY} points will be applied.")
    print(f"Official hint: {hint}")
    return guessed, hints_used

def calculate_score(word: str, wrong_count: int, hints_used: int, won: bool) -> int:
    """Calculate final score based on performance."""
    if not won:
        return 0
    base = POINTS_PER_WIN
    correct_letters = len(set(word))
    base += correct_letters * POINTS_PER_CORRECT_GUESS
    penalty = wrong_count * 5 + hints_used * HINT_PENALTY
    return max(0, base - penalty)

def print_rules() -> None:
    """Print game rules and scoring."""
    print_header()
    print("RULES:")
    print("1. Guess the hidden word one letter at a time.")
    print(f"2. You have {MAX_WRONG_GUESSES} wrong guesses before the game ends.")
    print("3. Type 'hint' to reveal a letter and the official clue, but lose points.")
    print("4. Only A-Z letters count. Repeated guesses don't count against you.")
    print("5. Win by revealing all letters before running out of attempts.")
    print()
    print("SCORING:")
    print(f"- Base win: {POINTS_PER_WIN} points")
    print(f"- Each unique letter in word: +{POINTS_PER_CORRECT_GUESS} points")
    print("- Each wrong guess: -5 points")
    print(f"- Each hint used: -{HINT_PENALTY} points")
    print_divider()
    input("Press Enter to continue...")

# ---------------------------
# Game Statistics Class
# ---------------------------

class GameStats:
    """Track stats across multiple rounds for a player."""

    def __init__(self, player_name: str):
        self.player_name = player_name
        self.games_played = 0
        self.games_won = 0
        self.total_score = 0
        self.best_score = 0
        self.total_wrong_guesses = 0
        self.total_hints_used = 0
        self.words_seen: List[str] = []

    def record_game(self, word: str, won: bool, score: int, wrong: int, hints: int) -> None:
        """Update stats after a game ends."""
        self.games_played += 1
        self.total_wrong_guesses += wrong
        self.total_hints_used += hints
        self.words_seen.append(word)
        if won:
            self.games_won += 1
            self.total_score += score
            self.best_score = max(self.best_score, score)

    def win_rate(self) -> float:
        """Return win rate as percentage."""
        if self.games_played == 0:
            return 0.0
        return (self.games_won / self.games_played) * 100

    def average_score(self) -> float:
        """Return average score per win."""
        if self.games_won == 0:
            return 0.0
        return self.total_score / self.games_won

    def display(self) -> None:
        """Print formatted statistics."""
        print_divider("=")
        print(f"STATISTICS FOR {self.player_name.upper()}")
        print_divider("=")
        print(f"Games Played: {self.games_played}")
        print(f"Games Won: {self.games_won}")
        print(f"Win Rate: {self.win_rate():.1f}%")
        print(f"Total Score: {self.total_score}")
        print(f"Best Score: {self.best_score}")
        print(f"Avg Score per Win: {self.average_score():.1f}")
        print(f"Total Wrong Guesses:{self.total_wrong_guesses}")
        print(f"Total Hints Used: {self.total_hints_used}")
        if self.words_seen:
            print(f"Last Word: {self.words_seen[-1].title()}")
        print_divider("=")

# ---------------------------
# Main Game Loop
# ---------------------------

def play_round(stats: GameStats, category: str, difficulty: str) -> None:
    """Play a single round of hangman."""
    word, hint = get_random_word(category, difficulty)
    guessed: Set[str] = set()
    wrong: Set[str] = set()
    wrong_count = 0
    hints_used = 0
    won = False

    clear_screen()
    print_header()
    print(f"Player: {stats.player_name} | Category: {category} | Difficulty: {difficulty.title()}")
    print_divider()

    while wrong_count < MAX_WRONG_GUESSES:
        display_game_state(word, guessed, wrong, wrong_count)

        # Check win condition
        if all(ch in guessed for ch in word):
            won = True
            break

        guess = get_guess(guessed, wrong)

        if guess == "hint":
            guessed, hints_used = reveal_hint(word, guessed, hint, hints_used)
            input("Press Enter to continue...")
            clear_screen()
            print_header()
            print(f"Player: {stats.player_name} | Category: {category} | Difficulty: {difficulty.title()}")
            print_divider()
            continue

        if guess in word:
            guessed.add(guess)
            print(f"Good! '{guess.upper()}' is in the word.")
            time.sleep(0.8)
        else:
            wrong.add(guess)
            wrong_count += 1
            print(f"Sorry, '{guess.upper()}' is not in the word.")
            time.sleep(0.8)

        clear_screen()
        print_header()
        print(f"Player: {stats.player_name} | Category: {category} | Difficulty: {difficulty.title()}")
        print_divider()

    # Game end
    display_game_state(word, guessed, wrong, wrong_count)
    score = calculate_score(word, wrong_count, hints_used, won)

    if won:
        slow_print(f"Congratulations {stats.player_name}! You won!", 0.03)
        print(f"The word was: {word.upper()}")
        print(f"You scored {score} points this round!")
    else:
        slow_print("Game Over! You ran out of attempts.", 0.03)
        print(f"The word was: {word.upper()}")
        print("Better luck next time!")

    print()
    print(f"Official hint was: {hint}")
    print_divider()
    stats.record_game(word, won, score, wrong_count, hints_used)
    input("Press Enter to continue...")

def main_menu() -> str:
    """Display main menu and return user choice."""
    clear_screen()
    print_header()
    print("MAIN MENU")
    print_divider()
    print("1. Play New Game")
    print("2. View Rules")
    print("3. View Statistics")
    print("4. Quit")
    print_divider()
    while True:
        choice = input("Select option 1-4: ").strip()
        if choice in {"1", "2", "3", "4"}:
            return choice
        print("Invalid choice. Enter 1, 2, 3, or 4.")

def play_session(stats: GameStats) -> None:
    """Handle a play session: choose settings and play rounds until user stops."""
    while True:
        clear_screen()
        print_header()
        category = choose_category()
        difficulty = choose_difficulty()
        play_round(stats, category, difficulty)

        clear_screen()
        print_header()
        again = input("Play another round? Y/N: ").strip().lower()
        if again not in {"y", "yes"}:
            break

def main() -> None:
    """Main entry point for the game."""
    clear_screen()
    print_header()
    slow_print("Welcome to Hangman: Extended Edition!", 0.025)
    print()
    player_name = get_player_name()
    stats = GameStats(player_name)

    while True:
        choice = main_menu()
        if choice == "1":
            play_session(stats)
        elif choice == "2":
            clear_screen()
            print_rules()
        elif choice == "3":
            clear_screen()
            stats.display()
            input("\nPress Enter to return to menu...")
        elif choice == "4":
            clear_screen()
            print_header()
            print(f"Thanks for playing, {stats.player_name}!")
            stats.display()
            print("\nGoodbye!")
            break

# ---------------------------
# Entry Point
# ---------------------------

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nGame interrupted. Thanks for playing!")
        sys.exit(0)
    except Exception as e:
        print(f"\nAn unexpected error occurred: {e}")
        print("Please report this issue.")
        sys.exit(1)

# ---------------------------
# End of File
# ---------------------------
# Total lines: ~400
# Features included:
# 1. Multiple categories: Animals, Countries, Programming
# 2. Three difficulty levels per category
# 3. Hints with penalty system
# 4. ASCII hangman drawings
# 5. Score calculation and tracking
# 6. Player statistics across sessions
# 7. Rules screen and main menu
# 8. Input validation and error handling
# 9. Replay without restarting program
# 10. Type hints and docstrings for clarity
# 11. Cross-platform screen clearing
# 12. Slow print for dramatic effect
# 13. Graceful exit on Ctrl+C
# 14. Extensive word bank with clues
# 15. Verbose structure for readability and extension