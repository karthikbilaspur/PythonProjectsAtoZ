#!/usr/bin/env python3
"""
Higher or Lower Card Game
A terminal-based card guessing game with ASCII art
Approximately 300 lines with comments and spacing
"""

import random
import time
import os
import sys

# ===============================
# CONFIGURATION & CONSTANTS
# ===============================

SUITS = ['Hearts ♥', 'Diamonds ♦', 'Clubs ♣', 'Spades ♠']
VALUES = ['A', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K']
VALUE_MAP = {v: i + 1 for i, v in enumerate(VALUES)} # A=1, K=13

SUIT_SYMBOLS = {
    'Hearts': '♥',
    'Diamonds': '♦',
    'Clubs': '♣',
    'Spades': '♠'
}

# ===============================
# CARD CLASS
# ===============================

class Card:
    """Represents a single playing card with suit and value."""

    def __init__(self, suit, value):
        """Initialize card with suit and value."""
        self.suit = suit
        self.value = value
        self.suit_symbol = SUIT_SYMBOLS[suit.split()[0]]

    def get_numeric_value(self):
        """Return numeric value for comparison: A=1, 2=2,..., K=13"""
        return VALUE_MAP[self.value]

    def __str__(self):
        """String representation: '7 of Hearts ♥'"""
        return f"{self.value} of {self.suit}"

    def __repr__(self):
        """Debug representation"""
        return f"Card('{self.suit}', '{self.value}')"

    def get_ascii_art(self):
        """Generate ASCII art for the card"""
        lines = []
        val = self.value.ljust(2) if len(self.value) == 1 else self.value
        val_r = self.value.rjust(2) if len(self.value) == 1 else self.value

        # Top border
        lines.append("┌─────────┐")
        # Top value
        lines.append(f"│{val} │")
        # Empty lines
        lines.append("│ │")
        # Middle with suit
        lines.append(f"│ {self.suit_symbol} │")
        # Empty lines
        lines.append("│ │")
        # Bottom value
        lines.append(f"│ {val_r}│")
        # Bottom border
        lines.append("└─────────┘")

        return "\n".join(lines)

# ===============================
# DECK CLASS
# ===============================

class Deck:
    """Standard 52-card deck with shuffle and deal functionality."""

    def __init__(self):
        """Create a new ordered deck."""
        self.cards = []
        self.discarded = []
        self.build()

    def build(self):
        """Build a fresh 52-card deck."""
        self.cards = []
        for suit in SUITS:
            for value in VALUES:
                self.cards.append(Card(suit, value))

    def shuffle(self):
        """Shuffle the deck using Fisher-Yates algorithm."""
        random.shuffle(self.cards)

    def deal(self):
        """Deal one card from the top of the deck."""
        if len(self.cards) == 0:
            return None
        card = self.cards.pop()
        self.discarded.append(card)
        return card

    def cards_remaining(self):
        """Return number of cards left in deck."""
        return len(self.cards)

    def reset(self):
        """Reset deck to full 52 cards and shuffle."""
        self.build()
        self.shuffle()
        self.discarded = []

    def __len__(self):
        """Allow len(deck) syntax."""
        return len(self.cards)

# ===============================
# GAME CLASS
# ===============================

class HigherLowerGame:
    """Main game logic for Higher or Lower."""

    def __init__(self):
        """Initialize game state."""
        self.deck = Deck()
        self.score = 0
        self.streak = 0
        self.best_streak = 0
        self.rounds_played = 0
        self.current_card = None
        self.game_active = False

    def start_new_game(self):
        """Reset everything and start fresh game."""
        self.deck.reset()
        self.score = 0
        self.streak = 0
        self.best_streak = 0
        self.rounds_played = 0
        self.game_active = True
        self.current_card = self.deck.deal()
        self.clear_screen()
        self.print_welcome()

    def clear_screen(self):
        """Clear terminal screen for better UX."""
        os.system('cls' if os.name == 'nt' else 'clear')

    def print_welcome(self):
        """Display welcome message and rules."""
        print("=" * 50)
        print(" HIGHER OR LOWER CARD GAME")
        print("=" * 50)
        print()
        print("Rules:")
        print("1. Guess if the next card is Higher or Lower")
        print("2. A = 1, J = 11, Q = 12, K = 13")
        print("3. Same value = lose the round")
        print("4. Deck reshuffles when empty")
        print()
        print("Commands: 'h' = higher, 'l' = lower, 'q' = quit")
        print("=" * 50)
        print()
        time.sleep(1)

    def display_current_state(self):
        """Show current card, score, and game stats."""
        print("\n" + "-" * 50)
        print(f"Score: {self.score} | Streak: {self.streak} | Best: {self.best_streak}")
        print(f"Cards remaining: {self.deck.cards_remaining()}")
        print(f"Round: {self.rounds_played + 1}")
        print("-" * 50)
        print("\nCurrent Card:")
        print(self.current_card.get_ascii_art())
        print(f"\n>>> {self.current_card} <<<")
        print()

    def get_user_guess(self):
        """Get and validate user input."""
        while True:
            guess = input("Higher or Lower? (h/l/q): ").lower().strip()
            if guess in ['h', 'higher']:
                return 'higher'
            elif guess in ['l', 'lower']:
                return 'lower'
            elif guess in ['q', 'quit', 'exit']:
                return 'quit'
            else:
                print("Invalid input. Please enter 'h' for higher, 'l' for lower, or 'q' to quit.")

    def check_guess(self, guess, next_card):
        """Compare guess to actual result and update score."""
        current_val = self.current_card.get_numeric_value()
        next_val = next_card.get_numeric_value()

        print("\nNext Card:")
        print(next_card.get_ascii_art())
        print(f"\n>>> {next_card} <<<")
        time.sleep(0.5)

        # Determine actual relationship
        if next_val > current_val:
            actual = 'higher'
        elif next_val < current_val:
            actual = 'lower'
        else:
            actual = 'same'

        print(f"\n{self.current_card.value} vs {next_card.value}")
        print(f"The next card was {actual.upper()}!")

        # Check if guess was correct
        if guess == actual:
            self.score += 1
            self.streak += 1
            if self.streak > self.best_streak:
                self.best_streak = self.streak
            print("✓ Correct! +1 point")
            if self.streak >= 3:
                print(f"🔥 You're on fire! {self.streak} in a row!")
        else:
            if actual == 'same':
                print("✗ Same value! You lose this round.")
            else:
                print(f"✗ Wrong! It was {actual}.")
            print(f"Streak broken at {self.streak}")
            self.streak = 0

        return guess == actual

    def play_round(self):
        """Play one round of the game."""
        # Check if deck is empty
        if self.deck.cards_remaining() == 0:
            print("\n*** Deck empty! Reshuffling... ***")
            time.sleep(1)
            self.deck.reset()
            print("Fresh deck ready!\n")

        self.display_current_state()
        guess = self.get_user_guess()

        if guess == 'quit':
            return False

        next_card = self.deck.deal()
        if next_card is None:
            print("Error: No cards left!")
            return False

        self.check_guess(guess, next_card)
        self.current_card = next_card
        self.rounds_played += 1

        input("\nPress Enter to continue...")
        self.clear_screen()
        return True

    def play(self):
        """Main game loop."""
        self.start_new_game()

        while self.game_active:
            should_continue = self.play_round()
            if not should_continue:
                break

        self.game_over()

    def game_over(self):
        """Display final stats when game ends."""
        self.clear_screen()
        print("\n" + "=" * 50)
        print(" GAME OVER")
        print("=" * 50)
        print(f"\nFinal Score: {self.score}")
        print(f"Best Streak: {self.best_streak}")
        print(f"Rounds Played: {self.rounds_played}")

        if self.rounds_played > 0:
            accuracy = (self.score / self.rounds_played) * 100
            print(f"Accuracy: {accuracy:.1f}%")

        print("\nThanks for playing!")
        print("=" * 50 + "\n")

# ===============================
# MAIN EXECUTION
# ===============================

def main():
    """Entry point - handles replay loop."""
    game = HigherLowerGame()

    while True:
        game.play()

        # Ask to play again
        while True:
            again = input("Play again? (y/n): ").lower().strip()
            if again in ['y', 'yes']:
                break
            elif again in ['n', 'no', 'q', 'quit']:
                print("\nGoodbye! 👋")
                sys.exit(0)
            else:
                print("Please enter 'y' or 'n'")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nGame interrupted. Thanks for playing!")
        sys.exit(0)
    except Exception as e:
        print(f"\nAn error occurred: {e}")
        sys.exit(1)