#!/usr/bin/env python3
"""
2048 CLI Clone
Terminal version with WASD controls and animations
Approximately 375 lines with comments and spacing
"""

import random
import os
import sys
import time
import json

# ===============================
# GAME CONFIGURATION
# ===============================

SIZE = 4
WIN_TILE = 2048
SAVE_FILE = "2048_save.json"

# Color codes for different tile values
COLORS = {
    0: '\033[0m', # default
    2: '\033[97m', # white
    4: '\033[93m', # yellow
    8: '\033[33m', # orange
    16: '\033[91m', # red
    32: '\033[95m', # magenta
    64: '\033[94m', # blue
    128: '\033[96m', # cyan
    256: '\033[92m', # green
    512: '\033[35m', # purple
    1024: '\033[31m', # bright red
    2048: '\033[1;33m', # bold yellow
    4096: '\033[1;35m', # bold purple
    8192: '\033[1;31m', # bold red
}
RESET = '\033[0m'

# ===============================
# BOARD CLASS
# ===============================

class Board:
    """2048 game board with 4x4 grid."""

    def __init__(self):
        """Initialize empty board."""
        self.grid = [[0 for _ in range(SIZE)] for _ in range(SIZE)]
        self.score = 0
        self.moves = 0
        self.previous_state = None
        self.previous_score = 0

    def save_state(self):
        """Save current state for undo."""
        self.previous_state = [row[:] for row in self.grid]
        self.previous_score = self.score

    def undo(self):
        """Restore previous state."""
        if self.previous_state:
            self.grid = [row[:] for row in self.previous_state]
            self.score = self.previous_score
            self.previous_state = None
            return True
        return False

    def add_random_tile(self):
        """Add 2 or 4 to random empty cell."""
        empty = [(r, c) for r in range(SIZE) for c in range(SIZE) if self.grid[r][c] == 0]
        if empty:
            r, c = random.choice(empty)
            self.grid[r][c] = 4 if random.random() < 0.1 else 2
            return True
        return False

    def slide_row_left(self, row):
        """Slide and merge one row to the left."""
        # Remove zeros
        new_row = [val for val in row if val!= 0]

        # Merge adjacent equal values
        i = 0
        while i < len(new_row) - 1:
            if new_row[i] == new_row[i + 1]:
                new_row[i] *= 2
                self.score += new_row[i]
                new_row.pop(i + 1)
            i += 1

        # Pad with zeros
        new_row.extend([0] * (SIZE - len(new_row)))
        return new_row

    def move_left(self):
        """Move all tiles left."""
        self.save_state()
        moved = False
        for r in range(SIZE):
            new_row = self.slide_row_left(self.grid[r])
            if new_row!= self.grid[r]:
                moved = True
                self.grid[r] = new_row
        return moved

    def move_right(self):
        """Move all tiles right."""
        self.save_state()
        moved = False
        for r in range(SIZE):
            reversed_row = self.grid[r][::-1]
            new_row = self.slide_row_left(reversed_row)
            new_row = new_row[::-1]
            if new_row!= self.grid[r]:
                moved = True
                self.grid[r] = new_row
        return moved

    def move_up(self):
        """Move all tiles up."""
        self.save_state()
        moved = False
        for c in range(SIZE):
            col = [self.grid[r][c] for r in range(SIZE)]
            new_col = self.slide_row_left(col)
            if new_col!= col:
                moved = True
                for r in range(SIZE):
                    self.grid[r][c] = new_col[r]
        return moved

    def move_down(self):
        """Move all tiles down."""
        self.save_state()
        moved = False
        for c in range(SIZE):
            col = [self.grid[r][c] for r in range(SIZE)][::-1]
            new_col = self.slide_row_left(col)
            new_col = new_col[::-1]
            if new_col!= [self.grid[r][c] for r in range(SIZE)]:
                moved = True
                for r in range(SIZE):
                    self.grid[r][c] = new_col[r]
        return moved

    def can_move(self):
        """Check if any moves are possible."""
        # Check for empty cells
        for r in range(SIZE):
            for c in range(SIZE):
                if self.grid[r][c] == 0:
                    return True

        # Check for possible merges
        for r in range(SIZE):
            for c in range(SIZE):
                val = self.grid[r][c]
                # Check right
                if c < SIZE - 1 and self.grid[r][c + 1] == val:
                    return True
                # Check down
                if r < SIZE - 1 and self.grid[r + 1][c] == val:
                    return True
        return False

    def has_won(self):
        """Check if 2048 tile exists."""
        for r in range(SIZE):
            for c in range(SIZE):
                if self.grid[r][c] >= WIN_TILE:
                    return True
        return False

    def get_max_tile(self):
        """Return highest tile value."""
        return max(max(row) for row in self.grid)

# ===============================
# GAME CLASS
# ===============================

class Game2048:
    """Main game controller."""

    def __init__(self):
        """Initialize game."""
        self.board = Board()
        self.best_score = 0
        self.won = False
        self.game_over = False
        self.load_game()

    def clear_screen(self):
        """Clear terminal."""
        os.system('cls' if os.name == 'nt' else 'clear')

    def save_game(self):
        """Save game state to file."""
        try:
            data = {
                'grid': self.board.grid,
                'score': self.board.score,
                'best_score': self.best_score,
                'moves': self.board.moves,
                'won': self.won
            }
            with open(SAVE_FILE, 'w') as f:
                json.dump(data, f)
        except:
            pass

    def load_game(self):
        """Load game state from file."""
        try:
            with open(SAVE_FILE, 'r') as f:
                data = json.load(f)
                self.board.grid = data['grid']
                self.board.score = data['score']
                self.best_score = data['best_score']
                self.board.moves = data['moves']
                self.won = data.get('won', False)
        except:
            # Start new game
            self.board.add_random_tile()
            self.board.add_random_tile()

    def format_tile(self, value):
        """Format tile with color and padding."""
        if value == 0:
            return f"{RESET}. {RESET}"

        color = COLORS.get(value, COLORS[8192])
        if value < 100:
            return f"{color}{value:^3}{RESET}"
        elif value < 1000:
            return f"{color}{value:^3}{RESET}"
        else:
            return f"{color}{value:^3}{RESET}"

    def draw_board(self):
        """Render the game board."""
        print("\n " + "┌" + "────" * SIZE + "┐")

        for r in range(SIZE):
            print(" │", end="")
            for c in range(SIZE):
                tile = self.format_tile(self.board.grid[r][c])
                print(f"{tile}│", end="")
            print()

            if r < SIZE - 1:
                print(" ├" + "────" * SIZE + "┤")

        print(" └" + "────" * SIZE + "┘\n")

    def display_header(self):
        """Show score and stats."""
        print("=" * 60)
        print(" 🔢 2048 🔢".center(60))
        print("=" * 60)
        print(f" Score: {self.board.score:<10} Best: {self.best_score:<10} Moves: {self.board.moves}")
        print(f" Max Tile: {self.board.get_max_tile()}")
        print("-" * 60)

    def get_input(self):
        """Get player input with WASD or arrows."""
        print("\n Controls: W/A/S/D or ↑↓←→ to move")
        print(" U=Undo, R=Reset, Q=Quit, H=Help")

        try:
            # Try to get single keypress
            import tty, termios
            fd = sys.stdin.fileno()
            old = termios.tcgetattr(fd)
            try:
                tty.setraw(fd)
                ch = sys.stdin.read(1)
                # Handle arrow keys
                if ch == '\x1b':
                    ch += sys.stdin.read(2)
            finally:
                termios.tcsetattr(fd, termios.TCSADRAIN, old)
        except:
            # Fallback to input()
            ch = input(" > ").strip().lower()
            return ch

        # Map keys
        key_map = {
            'w': 'w', '\x1b[A': 'w',
            's': 's', '\x1b[B': 's',
            'a': 'a', '\x1b[D': 'a',
            'd': 'd', '\x1b[C': 'd',
            'u': 'u', 'r': 'r', 'q': 'q', 'h': 'h'
        }
        return key_map.get(ch, ch)

    def show_help(self):
        """Display help screen."""
        self.clear_screen()
        print("=" * 60)
        print(" HELP".center(60))
        print("=" * 60)
        print("\n Objective:")
        print(" Join tiles to reach 2048!")
        print("\n How to play:")
        print(" • Use W/A/S/D or arrow keys to slide tiles")
        print(" • Tiles with same number merge when they touch")
        print(" • After each move, a new 2 or 4 appears")
        print(" • Game ends when no moves are left")
        print("\n Controls:")
        print(" • W or ↑ = Up")
        print(" • S or ↓ = Down")
        print(" • A or ← = Left")
        print(" • D or → = Right")
        print(" • U = Undo last move")
        print(" • R = Reset game")
        print(" • Q = Quit and save")
        print("\n Strategy:")
        print(" • Keep high tiles in a corner")
        print(" • Build chains of doubling values")
        print(" • Avoid filling the board")
        print("=" * 60)
        input("\n Press Enter to continue...")

    def reset_game(self):
        """Start new game."""
        self.board = Board()
        self.won = False
        self.game_over = False
        self.board.add_random_tile()
        self.board.add_random_tile()

    def play(self):
        """Main game loop."""
        while True:
            self.clear_screen()
            self.display_header()
            self.draw_board()

            # Check win
            if not self.won and self.board.has_won():
                self.won = True
                print("\n" + "★" * 60)
                print(" 🎉 YOU REACHED 2048! YOU WIN! 🎉".center(60))
                print("★" * 60)
                print("\n Keep playing to get higher scores!")
                time.sleep(2)

            # Check game over
            if not self.board.can_move():
                self.game_over = True
                print("\n" + "=" * 60)
                print(" GAME OVER!".center(60))
                print("=" * 60)
                print(f"\n Final Score: {self.board.score}")
                print(f" Max Tile: {self.board.get_max_tile()}")
                print(f" Total Moves: {self.board.moves}")
                print("=" * 60)

            # Update best score
            if self.board.score > self.best_score:
                self.best_score = self.board.score

            # Get input
            if self.game_over:
                print("\n R=New Game, Q=Quit")
            inp = self.get_input()

            # Process input
            moved = False
            if inp in ['q', 'quit']:
                self.save_game()
                break
            elif inp in ['r', 'reset']:
                self.reset_game()
            elif inp in ['h', 'help']:
                self.show_help()
            elif inp in ['u', 'undo']:
                if self.board.undo():
                    self.board.moves -= 1
                continue
            elif inp in ['w', 'up']:
                moved = self.board.move_up()
            elif inp in ['s', 'down']:
                moved = self.board.move_down()
            elif inp in ['a', 'left']:
                moved = self.board.move_left()
            elif inp in ['d', 'right']:
                moved = self.board.move_right()

            # Add new tile if moved
            if moved and not self.game_over:
                self.board.moves += 1
                self.board.add_random_tile()
                self.save_game()

        # Exit
        self.clear_screen()
        print("\n Thanks for playing 2048! 👋\n")
        print(f" Best Score: {self.best_score}")
        print(f" Best Tile: {self.board.get_max_tile()}\n")

# ===============================
# MAIN
# ===============================

def main():
    """Entry point."""
    game = Game2048()
    try:
        game.play()
    except KeyboardInterrupt:
        game.save_game()
        print("\n\n Game saved. Goodbye!\n")
    except Exception as e:
        print(f"\n Error: {e}\n")

if __name__ == "__main__":
    main()