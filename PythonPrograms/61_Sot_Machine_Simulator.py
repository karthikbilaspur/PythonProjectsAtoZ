#!/usr/bin/env python3
"""
Slot Machine Simulator
3x3 grid, 5 paylines, wilds, scatters, free spins
Approximately 380 lines with comments and spacing
"""

import random
import time
import os
import sys

# ===============================
# GAME CONFIGURATION
# ===============================

# Symbol definitions: name, payout for 3, weight for RNG
SYMBOLS = {
    'CHERRY': {'char': '🍒', 'payout_3': 5, 'weight': 25},
    'LEMON': {'char': '🍋', 'payout_3': 8, 'weight': 20},
    'ORANGE': {'char': '🍊', 'payout_3': 10, 'weight': 18},
    'PLUM': {'char': '🟣', 'payout_3': 15, 'weight': 15},
    'BELL': {'char': '🔔', 'payout_3': 25, 'weight': 10},
    'BAR': {'char': '📊', 'payout_3': 50, 'weight': 7},
    'SEVEN': {'char': '7️⃣', 'payout_3': 100, 'weight': 3},
    'WILD': {'char': '⭐', 'payout_3': 0, 'weight': 1}, # substitutes
    'SCATTER':{'char': '💎', 'payout_3': 0, 'weight': 1}, # free spins
}

# Build weighted list for RNG
SYMBOL_POOL = []
for name, data in SYMBOLS.items():
    SYMBOL_POOL.extend([name] * data['weight'])

# Paylines: 3x3 grid indices [0,1,2] [3,4,5] [6,7,8]
PAYLINES = {
    1: [3, 4, 5], # middle row
    2: [0, 1, 2], # top row
    3: [6, 7, 8], # bottom row
    4: [0, 4, 8], # diagonal \
    5: [2, 4, 6], # diagonal /
}

STARTING_BALANCE = 1000
MIN_BET = 1
MAX_BET = 100
FREE_SPIN_TRIGGER = 3 # scatters needed

# ===============================
# SLOT MACHINE CLASS
# ===============================

class SlotMachine:
    """Main slot machine logic and state."""

    def __init__(self):
        """Initialize game state."""
        self.balance = STARTING_BALANCE
        self.bet = 10
        self.last_win = 0
        self.total_spins = 0
        self.total_wagered = 0
        self.total_won = 0
        self.free_spins = 0
        self.in_bonus = False
        self.grid = [''] * 9 # 3x3 flattened
        self.spinning = False

    def clear_screen(self):
        """Clear terminal for animation."""
        os.system('cls' if os.name == 'nt' else 'clear')

    def print_header(self):
        """Display game header with stats."""
        print("=" * 55)
        print(" 🎰 LUCKY SPINS SLOT MACHINE 🎰".center(55))
        print("=" * 55)
        print(f" Balance: ${self.balance:<10} Bet: ${self.bet:<6} Win: ${self.last_win}")
        print(f" Spins: {self.total_spins:<10} RTP: {self.get_rtp():.1f}%")
        if self.free_spins > 0:
            print(f" 🔥 FREE SPINS REMAINING: {self.free_spins} 🔥")
        print("-" * 55)

    def get_rtp(self):
        """Calculate return to player percentage."""
        if self.total_wagered == 0:
            return 0.0
        return (self.total_won / self.total_wagered) * 100

    def display_grid(self, spinning=False):
        """Render 3x3 slot grid with ASCII art."""
        symbols = []
        for i in range(9):
            if spinning and self.grid[i]:
                # Show random symbol during spin animation
                symbols.append(SYMBOLS[random.choice(list(SYMBOLS.keys()))]['char'])
            elif self.grid[i]:
                symbols.append(SYMBOLS[self.grid[i]]['char'])
            else:
                symbols.append('❓')

        print("\n ┌─────┬─────┬─────┐")
        print(f" │ {symbols[0]} │ {symbols[1]} │ {symbols[2]} │")
        print(" ├─────┼─────┼─────┤")
        print(f" Line 1> │ {symbols[3]} │ {symbols[4]} │ {symbols[5]} │ <Line 1")
        print(" ├─────┼─────┼─────┤")
        print(f" │ {symbols[6]} │ {symbols[7]} │ {symbols[8]} │")
        print(" └─────┴─────┴─────┘")
        print(" Lines 2,4,5,3 also active\n")

    def spin_reels(self):
        """Generate new symbols for 3x3 grid with animation."""
        self.spinning = True

        # Spin animation - 8 frames
        for frame in range(8):
            self.clear_screen()
            self.print_header()

            # Fill grid progressively for reel-stop effect
            for i in range(9):
                if frame >= i // 3 + 2: # stagger stops
                    self.grid[i] = random.choice(SYMBOL_POOL)
                else:
                    self.grid[i] = random.choice(SYMBOL_POOL)

            self.display_grid(spinning=True)
            print(f"\n Spinning{'...'[:frame%4]}")
            time.sleep(0.08 + frame * 0.02)

        self.spinning = False

        # Final result
        self.grid = [random.choice(SYMBOL_POOL) for _ in range(9)]
        self.clear_screen()
        self.print_header()
        self.display_grid()
        time.sleep(0.3)

    def count_scatters(self):
        """Count scatter symbols on screen."""
        return sum(1 for s in self.grid if s == 'SCATTER')

    def check_payline(self, line_indices):
        """Check a single payline for wins. Wilds substitute."""
        symbols = [self.grid[i] for i in line_indices]

        # Scatters don't pay on lines
        if 'SCATTER' in symbols:
            return 0, None

        # Get non-wild symbols
        non_wilds = [s for s in symbols if s!= 'WILD']

        if len(non_wilds) == 0: # all wilds
            return 0, None

        # Check if all non-wilds match
        target = non_wilds[0]
        wild_count = symbols.count('WILD')

        # 3 of a kind with wilds
        if symbols.count(target) + wild_count == 3:
            payout = SYMBOLS[target]['payout_3']
            # Wild multiplier
            if wild_count == 1:
                payout *= 2
            elif wild_count == 2:
                payout *= 4
            return payout, target

        return 0, None

    def calculate_wins(self):
        """Check all paylines and calculate total win."""
        total_win = 0
        winning_lines = []

        for line_num, indices in PAYLINES.items():
            win, symbol = self.check_payline(indices)
            if win > 0:
                line_win = win * self.bet
                total_win += line_win
                winning_lines.append((line_num, symbol, line_win))

        # Check scatters for free spins
        scatter_count = self.count_scatters()
        if scatter_count >= FREE_SPIN_TRIGGER and not self.in_bonus:
            free_spins_won = scatter_count * 5
            self.free_spins += free_spins_won
            winning_lines.append(('BONUS', 'SCATTER', f'{free_spins_won} Free Spins!'))

        return total_win, winning_lines

    def show_win_animation(self, winning_lines):
        """Display win details with effects."""
        if not winning_lines:
            print("\n No win. Try again!")
            return

        print("\n" + "★" * 55)
        print(" 🎉 WINNER! 🎉".center(55))
        print("★" * 55)

        for line_info in winning_lines:
            if line_info[0] == 'BONUS':
                print(f" 💎 {line_info[2]}")
            else:
                line_num, symbol, amount = line_info
                symbol_char = SYMBOLS[symbol]['char']
                print(f" Line {line_num}: {symbol_char} {symbol_char} → ${amount}")

        print("★" * 55)
        time.sleep(1.5)

    def place_bet(self):
        """Handle betting logic and free spins."""
        if self.free_spins > 0:
            self.free_spins -= 1
            self.in_bonus = True
            print(f"\n Using FREE SPIN! ({self.free_spins} left)")
            return True

        self.in_bonus = False

        if self.balance < self.bet:
            print(f"\n ⚠️ Insufficient balance! Min bet: ${MIN_BET}")
            self.bet = min(MIN_BET, self.balance)
            if self.bet == 0:
                return False

        self.balance -= self.bet
        self.total_wagered += self.bet
        return True

    def process_spin(self):
        """Execute one complete spin cycle."""
        if not self.place_bet():
            return False

        self.total_spins += 1
        self.spin_reels()

        win_amount, winning_lines = self.calculate_wins()
        self.last_win = win_amount
        self.balance += win_amount
        self.total_won += win_amount

        self.show_win_animation(winning_lines)

        return True

    def change_bet(self):
        """Let player adjust bet amount."""
        print(f"\n Current bet: ${self.bet}")
        print(f" Balance: ${self.balance}")
        print(f" Min: ${MIN_BET}, Max: ${MAX_BET}")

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
        """Display symbol payouts and rules."""
        self.clear_screen()
        print("=" * 55)
        print(" PAYTABLE & RULES".center(55))
        print("=" * 55)
        print("\n Symbol Payouts (3 of a kind):")
        print(" " + "-" * 51)

        for name, data in SYMBOLS.items():
            if name in ['WILD', 'SCATTER']:
                continue
            payout = data['payout_3'] * self.bet
            print(f" {data['char']} {name:<10} → ${payout}")

        print("\n Special Symbols:")
        print(" " + "-" * 51)
        print(f" ⭐ WILD → Substitutes for any symbol")
        print(f" → x2 multiplier with 1 wild")
        print(f" → x4 multiplier with 2 wilds")
        print(f" 💎 SCATTER → 3+ anywhere = 5 free spins each")
        print(f" → Pays regardless of paylines")

        print("\n Paylines:")
        print(" " + "-" * 51)
        print(" 5 active paylines: 3 horizontal + 2 diagonal")
        print(" Only middle row shown with arrows, all pay")

        print("\n" + "=" * 55)
        input("\n Press Enter to return...")

    def show_stats(self):
        """Display session statistics."""
        self.clear_screen()
        print("=" * 55)
        print(" SESSION STATISTICS".center(55))
        print("=" * 55)
        print(f"\n Starting Balance: ${STARTING_BALANCE}")
        print(f" Current Balance: ${self.balance}")
        print(f" Net Profit/Loss: ${self.balance - STARTING_BALANCE}")
        print(" " + "-" * 51)
        print(f" Total Spins: {self.total_spins}")
        print(f" Total Wagered: ${self.total_wagered}")
        print(f" Total Won: ${self.total_won}")
        print(f" Return to Player: {self.get_rtp():.2f}%")
        print(f" Free Spins Left: {self.free_spins}")
        print("\n" + "=" * 55)
        input("\n Press Enter to return...")

    def get_action(self):
        """Get player input for next action."""
        print("\n" + "-" * 55)
        print(" [SPACE] Spin [B] Bet [P] Paytable [S] Stats [Q] Quit")
        print("-" * 55)

        action = input(" Action: ").lower().strip()
        return action

    def run(self):
        """Main game loop."""
        self.clear_screen()
        print("\n" + "=" * 55)
        print(" Welcome to LUCKY SPINS!".center(55))
        print("=" * 55)
        print("\n Match 3 symbols on any of 5 paylines to win!")
        print(" ⭐ Wilds substitute and multiply wins")
        print(" 💎 3+ Scatters trigger free spins")
        print(f"\n Starting balance: ${self.balance}")
        input("\n Press Enter to start...")

        while self.balance > 0 or self.free_spins > 0:
            self.clear_screen()
            self.print_header()
            self.display_grid()

            action = self.get_action()

            if action in ['', ' ', 'spin']:
                if not self.process_spin():
                    break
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
        print("\n" + "=" * 55)
        print(" GAME OVER".center(55))
        print("=" * 55)

        profit = self.balance - STARTING_BALANCE
        print(f"\n Final Balance: ${self.balance}")

        if profit > 0:
            print(f" 🎉 You won ${profit}!")
        elif profit < 0:
            print(f" You lost ${abs(profit)}")
        else:
            print(" You broke even!")

        print(f"\n Total Spins: {self.total_spins}")
        print(f" Final RTP: {self.get_rtp():.2f}%")
        print("\n Thanks for playing Lucky Spins!")
        print("=" * 55 + "\n")

# ===============================
# MAIN EXECUTION
# ===============================

def main():
    """Entry point with replay loop."""
    while True:
        game = SlotMachine()

        try:
            game.run()
        except KeyboardInterrupt:
            print("\n\n Game interrupted.")
            break
        except Exception as e:
            print(f"\n Error: {e}")
            break

        # Ask to play again
        print()
        again = input(" Play again? (y/n): ").lower().strip()
        if again not in ['y', 'yes']:
            print("\n Goodbye! Thanks for playing! 👋\n")
            break

if __name__ == "__main__":
    main()