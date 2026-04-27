#!/usr/bin/env python3
"""
Poker Dice Simulator
Combines dice rolling with poker hand rankings
5 dice, 3 rolls max, betting system, stats tracking
Approximately 375 lines with comments and spacing
"""

import random
import time
import os
import sys
from collections import Counter

# ===============================
# GAME CONFIGURATION
# ===============================

DICE_FACES = {
    1: '⚀',
    2: '⚁',
    3: '⚂',
    4: '⚃',
    5: '⚄',
    6: '⚅'
}

# Poker hand rankings: name, base payout multiplier, rarity
HAND_RANKINGS = {
    'Five of a Kind': {'rank': 10, 'multiplier': 50, 'desc': 'All 5 dice match'},
    'Four of a Kind': {'rank': 9, 'multiplier': 25, 'desc': '4 dice match'},
    'Full House': {'rank': 8, 'multiplier': 15, 'desc': '3 of a kind + pair'},
    'Straight': {'rank': 7, 'multiplier': 12, 'desc': '1-2-3-4-5 or 2-3-4-5-6'},
    'Three of a Kind': {'rank': 6, 'multiplier': 5, 'desc': '3 dice match'},
    'Two Pair': {'rank': 5, 'multiplier': 3, 'desc': '2 pairs'},
    'One Pair': {'rank': 4, 'multiplier': 1, 'desc': '2 dice match'},
    'High Card': {'rank': 3, 'multiplier': 0, 'desc': 'No matches'},
}

STARTING_CHIPS = 500
MIN_BET = 5
MAX_BET = 100
MAX_ROLLS = 3

# ===============================
# DICE CLASS
# ===============================

class Die:
    """Single die with hold state."""

    def __init__(self):
        """Initialize die with random value."""
        self.value = random.randint(1, 6)
        self.held = False

    def roll(self):
        """Roll the die if not held."""
        if not self.held:
            self.value = random.randint(1, 6)

    def toggle_hold(self):
        """Toggle hold state."""
        self.held = not self.held

    def get_face(self):
        """Return unicode dice face."""
        return DICE_FACES[self.value]

    def __str__(self):
        """String representation."""
        return f"{self.value}"

# ===============================
# HAND EVALUATOR
# ===============================

class HandEvaluator:
    """Evaluates 5 dice for poker hands."""

    @staticmethod
    def evaluate(dice_values):
        """
        Evaluate list of 5 die values.
        Returns: (hand_name, hand_rank, kickers)
        """
        if len(dice_values)!= 5:
            return 'Invalid', 0, []

        counts = Counter(dice_values)
        count_values = sorted(counts.values(), reverse=True)
        unique_vals = sorted(counts.keys())

        # Check for Five of a Kind
        if count_values[0] == 5:
            return 'Five of a Kind', 10, [unique_vals[0]]

        # Check for Four of a Kind
        if count_values[0] == 4:
            four_val = [v for v, c in counts.items() if c == 4][0]
            kicker = [v for v, c in counts.items() if c == 1][0]
            return 'Four of a Kind', 9, [four_val, kicker]

        # Check for Full House: 3 + 2
        if count_values == [3, 2]:
            three_val = [v for v, c in counts.items() if c == 3][0]
            pair_val = [v for v, c in counts.items() if c == 2][0]
            return 'Full House', 8, [three_val, pair_val]

        # Check for Straight: 1-2-3-4-5 or 2-3-4-5-6
        if len(unique_vals) == 5:
            if unique_vals == [1, 2, 3, 4, 5] or unique_vals == [2, 3, 4, 5, 6]:
                return 'Straight', 7, [max(unique_vals)]

        # Check for Three of a Kind
        if count_values[0] == 3:
            three_val = [v for v, c in counts.items() if c == 3][0]
            kickers = sorted([v for v, c in counts.items() if c == 1], reverse=True)
            return 'Three of a Kind', 6, [three_val] + kickers

        # Check for Two Pair
        if count_values == [2, 2, 1]:
            pairs = sorted([v for v, c in counts.items() if c == 2], reverse=True)
            kicker = [v for v, c in counts.items() if c == 1][0]
            return 'Two Pair', 5, pairs + [kicker]

        # Check for One Pair
        if count_values == [2, 1, 1, 1]:
            pair_val = [v for v, c in counts.items() if c == 2][0]
            kickers = sorted([v for v, c in counts.items() if c == 1], reverse=True)
            return 'One Pair', 4, [pair_val] + kickers

        # High Card
        return 'High Card', 3, sorted(unique_vals, reverse=True)

    @staticmethod
    def get_payout(hand_name, bet):
        """Calculate payout for hand."""
        multiplier = HAND_RANKINGS[hand_name]['multiplier']
        return bet * multiplier

# ===============================
# POKER DICE GAME CLASS
# ===============================

class PokerDiceGame:
    """Main game logic and state management."""

    def __init__(self):
        """Initialize game state."""
        self.chips = STARTING_CHIPS
        self.bet = 10
        self.dice = [Die() for _ in range(5)]
        self.rolls_left = MAX_ROLLS
        self.round_num = 0
        self.total_wagered = 0
        self.total_won = 0
        self.hands_played = 0
        self.best_hand = None
        self.best_payout = 0
        self.hand_history = []

    def clear_screen(self):
        """Clear terminal screen."""
        os.system('cls' if os.name == 'nt' else 'clear')

    def print_header(self):
        """Display game header with stats."""
        print("=" * 60)
        print(" 🎲 POKER DICE 🎲".center(60))
        print("=" * 60)
        print(f" Chips: ${self.chips:<8} Bet: ${self.bet:<6} Round: {self.round_num}")
        print(f" Hands: {self.hands_played:<8} RTP: {self.get_rtp():.1f}%")
        print("-" * 60)

    def get_rtp(self):
        """Calculate return to player percentage."""
        if self.total_wagered == 0:
            return 0.0
        return (self.total_won / self.total_wagered) * 100

    def display_dice(self):
        """Render dice with hold indicators."""
        print("\n Dice:")
        print(" " + "─" * 56)

        # Top row: dice faces
        faces = " ".join([f" {d.get_face()} " for d in self.dice])
        print(f" │{faces}│")

        # Middle row: values
        values = " ".join([f" [{d.value}] " for d in self.dice])
        print(f" │{values}│")

        # Bottom row: hold status
        holds = " ".join([f" {'HLD' if d.held else ' '} " for d in self.dice])
        print(f" │{holds}│")

        # Position numbers
        positions = " ".join([f" {i+1} " for i in range(5)])
        print(f" │{positions}│")
        print(" " + "─" * 56)
        print(f"\n Rolls remaining: {self.rolls_left}")

    def roll_dice(self):
        """Roll all non-held dice with animation."""
        print("\n Rolling", end="")
        for _ in range(3):
            time.sleep(0.2)
            print(".", end="", flush=True)

        for die in self.dice:
            die.roll()

        print(" done!")
        time.sleep(0.3)

    def get_hold_input(self):
        """Get which dice to hold from player."""
        print("\n Enter dice positions to toggle hold (e.g. 1 3 5)")
        print(" Or press Enter to roll all, 'd' for done, 'a' for all hold")

        user_input = input(" Hold: ").lower().strip()

        if user_input == 'd' or user_input == 'done':
            return False
        elif user_input == 'a' or user_input == 'all':
            for die in self.dice:
                die.held = True
            return True
        elif user_input == '':
            for die in self.dice:
                die.held = False
            return True

        # Parse positions
        try:
            positions = [int(x) for x in user_input.split()]
            for pos in positions:
                if 1 <= pos <= 5:
                    self.dice[pos - 1].toggle_hold()
                else:
                    print(f" Invalid position: {pos}")
        except ValueError:
            print(" Invalid input. Use numbers 1-5")

        return True

    def show_current_hand(self):
        """Display current hand evaluation."""
        values = [d.value for d in self.dice]
        hand_name, rank, kickers = HandEvaluator.evaluate(values)
        payout = HandEvaluator.get_payout(hand_name, self.bet)

        print("\n" + "─" * 60)
        print(f" Current Hand: {hand_name}")
        print(f" Description: {HAND_RANKINGS[hand_name]['desc']}")
        if payout > 0:
            print(f" Potential Win: ${payout}")
        else:
            print(" Potential Win: $0 - No payout")
        print("─" * 60)

        return hand_name, payout

    def place_bet(self):
        """Validate and deduct bet."""
        if self.chips < self.bet:
            print(f"\n ⚠️ Not enough chips! Min bet: ${MIN_BET}")
            self.bet = min(MIN_BET, self.chips)
            if self.bet == 0:
                return False

        self.chips -= self.bet
        self.total_wagered += self.bet
        return True

    def play_round(self):
        """Execute one complete round of poker dice."""
        self.round_num += 1
        self.rolls_left = MAX_ROLLS

        # Reset dice
        for die in self.dice:
            die.held = False

        if not self.place_bet():
            return False

        # Initial roll
        self.roll_dice()

        # Rolling phase
        while self.rolls_left > 0:
            self.clear_screen()
            self.print_header()
            self.display_dice()
            self.show_current_hand()

            if self.rolls_left == 1:
                print("\n ⚠️ Last roll! Choose wisely.")
                input(" Press Enter to roll...")
                self.roll_dice()
                self.rolls_left -= 1
                break

            should_continue = self.get_hold_input()
            if not should_continue:
                break

            # Check if all held
            if all(d.held for d in self.dice):
                print("\n All dice held. Ending rolls.")
                time.sleep(1)
                break

            self.roll_dice()
            self.rolls_left -= 1

        # Final evaluation
        self.clear_screen()
        self.print_header()
        self.display_dice()

        values = [d.value for d in self.dice]
        hand_name, rank, kickers = HandEvaluator.evaluate(values)
        payout = HandEvaluator.get_payout(hand_name, self.bet)

        print("\n" + "★" * 60)
        print(" FINAL HAND".center(60))
        print("★" * 60)
        print(f"\n {hand_name}!")
        print(f" Dice: {values}")
        print(f" Rank: {rank}/10")

        if payout > 0:
            print(f"\n 🎉 YOU WIN ${payout}! 🎉")
            self.chips += payout
            self.total_won += payout

            if payout > self.best_payout:
                self.best_payout = payout
                self.best_hand = hand_name
        else:
            print(f"\n No payout. Better luck next time!")

        print("★" * 60)

        # Record history
        self.hands_played += 1
        self.hand_history.append({
            'round': self.round_num,
            'hand': hand_name,
            'dice': values.copy(),
            'bet': self.bet,
            'payout': payout
        })

        return True

    def change_bet(self):
        """Let player adjust bet amount."""
        print(f"\n Current bet: ${self.bet}")
        print(f" Chips: ${self.chips}")
        print(f" Range: ${MIN_BET} - ${MAX_BET}")

        try:
            new_bet = input(" Enter new bet (or Enter to keep): ").strip()
            if new_bet:
                new_bet = int(new_bet)
                if MIN_BET <= new_bet <= MAX_BET:
                    self.bet = new_bet
                    print(f" ✓ Bet set to ${self.bet}")
                else:
                    print(f" ✗ Bet must be ${MIN_BET}-${MAX_BET}")
        except ValueError:
            print(" ✗ Invalid number")

        time.sleep(1)

    def show_paytable(self):
        """Display hand rankings and payouts."""
        self.clear_screen()
        print("=" * 60)
        print(" PAYTABLE & HAND RANKINGS".center(60))
        print("=" * 60)
        print(f"\n Current Bet: ${self.bet}\n")
        print(f"{'Hand':<20} {'Multiplier':<12} {'Payout':<12} {'Description'}")
        print("-" * 60)

        for name, data in sorted(HAND_RANKINGS.items(),
                                key=lambda x: x[1]['rank'], reverse=True):
            mult = data['multiplier']
            payout = mult * self.bet
            desc = data['desc']
            print(f"{name:<20} x{mult:<11} ${payout:<11} {desc}")

        print("\n" + "=" * 60)
        print(" Rules:")
        print(" • Roll 5 dice, up to 3 times per hand")
        print(" • Hold any dice between rolls")
        print(" • Final hand scored like poker")
        print(" • Wilds not used - pure dice probability")
        print("=" * 60)
        input("\n Press Enter to return...")

    def show_stats(self):
        """Display session statistics."""
        self.clear_screen()
        print("=" * 60)
        print(" SESSION STATISTICS".center(60))
        print("=" * 60)
        print(f"\n Starting Chips: ${STARTING_CHIPS}")
        print(f" Current Chips: ${self.chips}")
        profit = self.chips - STARTING_CHIPS
        print(f" Net Profit/Loss: ${profit}")
        print(" " + "-" * 56)
        print(f" Hands Played: {self.hands_played}")
        print(f" Total Wagered: ${self.total_wagered}")
        print(f" Total Won: ${self.total_won}")
        print(f" Return to Player: {self.get_rtp():.2f}%")

        if self.best_hand:
            print(f"\n Best Hand: {self.best_hand}")
            print(f" Best Payout: ${self.best_payout}")

        if self.hand_history:
            print(f"\n Last 5 Hands:")
            print(" " + "-" * 56)
            for hand in self.hand_history[-5:]:
                result = f"+${hand['payout']}" if hand['payout'] > 0 else "Lose"
                print(f" Round {hand['round']}: {hand['hand']:<20} {result}")

        print("\n" + "=" * 60)
        input("\n Press Enter to return...")

    def get_action(self):
        """Get player menu choice."""
        print("\n" + "-" * 60)
        print(" [SPACE] Play [B] Bet [P] Paytable [S] Stats [Q] Quit")
        print("-" * 60)
        action = input(" Action: ").lower().strip()
        return action

    def run(self):
        """Main game loop."""
        self.clear_screen()
        print("\n" + "=" * 60)
        print(" Welcome to POKER DICE!".center(60))
        print("=" * 60)
        print("\n Combine luck and strategy!")
        print(" Roll 5 dice and make the best poker hand.")
        print(" You get 3 rolls - hold dice you want to keep.")
        print(f"\n Starting chips: ${self.chips}")
        input("\n Press Enter to start...")

        while self.chips >= MIN_BET:
            self.clear_screen()
            self.print_header()
            self.display_dice()

            action = self.get_action()

            if action in ['', ' ', 'play']:
                if not self.play_round():
                    break
                input("\n Press Enter to continue...")
            elif action == 'b':
                self.change_bet()
            elif action == 'p':
                self.show_paytable()
            elif action == 's':
                self.show_stats()
            elif action == 'q':
                break
            else:
                print(" Invalid action!")
                time.sleep(0.5)

        self.game_over()

    def game_over(self):
        """Display final results."""
        self.clear_screen()
        print("\n" + "=" * 60)
        print(" GAME OVER".center(60))
        print("=" * 60)

        profit = self.chips - STARTING_CHIPS
        print(f"\n Final Chips: ${self.chips}")

        if profit > 0:
            print(f" 🎉 You won ${profit}!")
        elif profit < 0:
            print(f" You lost ${abs(profit)}")
        else:
            print(" You broke even!")

        print(f"\n Hands Played: {self.hands_played}")
        print(f" Final RTP: {self.get_rtp():.2f}%")

        if self.best_hand:
            print(f" Best Hand: {self.best_hand} (${self.best_payout})")

        print("\n Thanks for playing Poker Dice!")
        print("=" * 60 + "\n")

# ===============================
# MAIN EXECUTION
# ===============================

def main():
    """Entry point with replay loop."""
    while True:
        game = PokerDiceGame()

        try:
            game.run()
        except KeyboardInterrupt:
            print("\n\n Game interrupted.")
            break
        except Exception as e:
            print(f"\n Error: {e}")
            break

        print()
        again = input(" Play again? (y/n): ").lower().strip()
        if again not in ['y', 'yes']:
            print("\n Goodbye! Thanks for playing! 👋\n")
            break

if __name__ == "__main__":
    main()