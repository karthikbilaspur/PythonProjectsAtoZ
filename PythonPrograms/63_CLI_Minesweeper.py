#!/usr/bin/env python3
"""
Minesweeper CLI
Simplified terminal version with auto-reveal and flagging
Approximately 360 lines with comments and spacing
"""

import random
import time
import os
import sys

# ===============================
# GAME CONFIGURATION
# ===============================

DEFAULT_ROWS = 9
DEFAULT_COLS = 9
DEFAULT_MINES = 10

CELL_HIDDEN = '⬜'
CELL_FLAG = '🚩'
CELL_MINE = '💣'
CELL_EMPTY = ' '

# ===============================
# CELL CLASS
# ===============================

class Cell:
    """Represents a single cell on the board."""

    def __init__(self):
        """Initialize empty cell."""
        self.is_mine = False
        self.is_revealed = False
        self.is_flagged = False
        self.adjacent_mines = 0

    def reveal(self):
        """Reveal this cell."""
        self.is_revealed = True
        self.is_flagged = False

    def toggle_flag(self):
        """Toggle flag on hidden cell."""
        if not self.is_revealed:
            self.is_flagged = not self.is_flagged

    def get_display(self):
        """Return character to display."""
        if self.is_flagged:
            return CELL_FLAG
        if not self.is_revealed:
            return CELL_HIDDEN
        if self.is_mine:
            return CELL_MINE
        if self.adjacent_mines == 0:
            return CELL_EMPTY
        return str(self.adjacent_mines)

# ===============================
# BOARD CLASS
# ===============================

class Board:
    """Minesweeper game board."""

    def __init__(self, rows, cols, num_mines):
        """Create board with given dimensions."""
        self.rows = rows
        self.cols = cols
        self.num_mines = min(num_mines, rows * cols - 1)
        self.grid = [[Cell() for _ in range(cols)] for _ in range(rows)]
        self.mines_placed = False
        self.game_over = False
        self.won = False
        self.start_time = None
        self.end_time = None
        self.first_click = True

    def place_mines(self, safe_row, safe_col):
        """Place mines randomly, avoiding first click position."""
        positions = []
        for r in range(self.rows):
            for c in range(self.cols):
                # Keep 3x3 area around first click safe
                if abs(r - safe_row) <= 1 and abs(c - safe_col) <= 1:
                    continue
                positions.append((r, c))

        # Randomly select mine positions
        mine_positions = random.sample(positions, self.num_mines)

        for r, c in mine_positions:
            self.grid[r][c].is_mine = True

        self.calculate_adjacent()
        self.mines_placed = True

    def calculate_adjacent(self):
        """Calculate adjacent mine counts for all cells."""
        for r in range(self.rows):
            for c in range(self.cols):
                if self.grid[r][c].is_mine:
                    continue

                count = 0
                for dr in [-1, 0, 1]:
                    for dc in [-1, 0, 1]:
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < self.rows and 0 <= nc < self.cols:
                            if self.grid[nr][nc].is_mine:
                                count += 1

                self.grid[r][c].adjacent_mines = count

    def reveal_cell(self, row, col):
        """Reveal cell and cascade if empty."""
        # Place mines on first click
        if self.first_click:
            self.place_mines(row, col)
            self.first_click = False
            self.start_time = time.time()

        if not self.is_valid(row, col):
            return False

        cell = self.grid[row][col]

        if cell.is_revealed or cell.is_flagged:
            return False

        cell.reveal()

        # Hit a mine
        if cell.is_mine:
            self.game_over = True
            self.won = False
            self.end_time = time.time()
            self.reveal_all_mines()
            return True

        # Empty cell - cascade reveal
        if cell.adjacent_mines == 0:
            self.cascade_reveal(row, col)

        # Check win condition
        if self.check_win():
            self.game_over = True
            self.won = True
            self.end_time = time.time()

        return True

    def cascade_reveal(self, row, col):
        """Recursively reveal adjacent empty cells."""
        for dr in [-1, 0, 1]:
            for dc in [-1, 0, 1]:
                nr, nc = row + dr, col + dc
                if self.is_valid(nr, nc):
                    cell = self.grid[nr][nc]
                    if not cell.is_revealed and not cell.is_mine:
                        cell.reveal()
                        if cell.adjacent_mines == 0:
                            self.cascade_reveal(nr, nc)

    def toggle_flag(self, row, col):
        """Toggle flag on a cell."""
        if not self.is_valid(row, col):
            return False

        if self.first_click:
            return False # Can't flag before first move

        cell = self.grid[row][col]
        if not cell.is_revealed:
            cell.toggle_flag()
            return True
        return False

    def reveal_all_mines(self):
        """Reveal all mines when game ends."""
        for r in range(self.rows):
            for c in range(self.cols):
                if self.grid[r][c].is_mine:
                    self.grid[r][c].is_revealed = True

    def check_win(self):
        """Check if all non-mine cells revealed."""
        for r in range(self.rows):
            for c in range(self.cols):
                cell = self.grid[r][c]
                if not cell.is_mine and not cell.is_revealed:
                    return False
        return True

    def is_valid(self, row, col):
        """Check if position is on board."""
        return 0 <= row < self.rows and 0 <= col < self.cols

    def count_flags(self):
        """Count number of flagged cells."""
        count = 0
        for r in range(self.rows):
            for c in range(self.cols):
                if self.grid[r][c].is_flagged:
                    count += 1
        return count

    def get_elapsed_time(self):
        """Get game time in seconds."""
        if self.start_time is None:
            return 0
        end = self.end_time if self.end_time else time.time()
        return int(end - self.start_time)

# ===============================
# GAME CLASS
# ===============================

class MinesweeperGame:
    """Main game controller."""

    def __init__(self):
        """Initialize with default settings."""
        self.rows = DEFAULT_ROWS
        self.cols = DEFAULT_COLS
        self.num_mines = DEFAULT_MINES
        self.board = None
        self.games_played = 0
        self.games_won = 0

    def clear_screen(self):
        """Clear terminal."""
        os.system('cls' if os.name == 'nt' else 'clear')

    def print_header(self):
        """Display game header."""
        print("=" * 60)
        print(" 💣 MINESWEEPER CLI 💣".center(60))
        print("=" * 60)

        if self.board:
            flags = self.board.count_flags()
            mines_left = self.board.num_mines - flags
            elapsed = self.board.get_elapsed_time()
            print(f" Mines: {self.board.num_mines} | Flags: {flags} | Left: {mines_left}")
            print(f" Time: {elapsed}s | Won: {self.games_won}/{self.games_played}")
        print("-" * 60)

    def display_board(self):
        """Render the game board."""
        # Column headers
        print("\n ", end="")
        for c in range(self.board.cols):
            print(f" {c}", end="")
        print()

        # Top border
        print(" ┌" + "──" * self.board.cols + "─┐")

        # Rows
        for r in range(self.board.rows):
            print(f"{r}│", end="")
            for c in range(self.board.cols):
                print(f" {self.board.grid[r][c].get_display()}", end="")
            print(" │")

        # Bottom border
        print(" └" + "──" * self.board.cols + "─┘")
        print()

    def get_settings(self):
        """Get custom game settings from user."""
        self.clear_screen()
        self.print_header()
        print("\n Game Setup:")
        print(f" 1. Beginner: 9x9, 10 mines")
        print(f" 2. Intermediate: 16x16, 40 mines")
        print(f" 3. Expert: 16x30, 99 mines")
        print(f" 4. Custom")

        choice = input("\n Select difficulty (1-4) or Enter for default: ").strip()

        if choice == '2':
            self.rows, self.cols, self.num_mines = 16, 16, 40
        elif choice == '3':
            self.rows, self.cols, self.num_mines = 16, 30, 99
        elif choice == '4':
            try:
                self.rows = int(input(" Rows (5-30): ") or DEFAULT_ROWS)
                self.cols = int(input(" Cols (5-30): ") or DEFAULT_COLS)
                max_mines = self.rows * self.cols - 9
                self.num_mines = int(input(f" Mines (1-{max_mines}): ") or DEFAULT_MINES)

                # Validate
                self.rows = max(5, min(30, self.rows))
                self.cols = max(5, min(30, self.cols))
                self.num_mines = max(1, min(max_mines, self.num_mines))
            except ValueError:
                print(" Invalid input. Using defaults.")
                time.sleep(1)

    def parse_input(self, user_input):
        """
        Parse user input.
        Returns: (action, row, col) or (None, None, None)
        Actions: 'reveal', 'flag', 'quit', 'help'
        """
        parts = user_input.lower().strip().split()

        if not parts:
            return None, None, None

        # Commands
        if parts[0] in ['q', 'quit', 'exit']:
            return 'quit', None, None
        if parts[0] in ['h', 'help', '?']:
            return 'help', None, None

        # Flag or reveal
        action = 'reveal'
        if parts[0] in ['f', 'flag']:
            action = 'flag'
            parts = parts[1:]

        # Parse coordinates
        if len(parts) >= 2:
            try:
                row = int(parts[0])
                col = int(parts[1])
                return action, row, col
            except ValueError:
                pass

        return None, None, None

    def show_help(self):
        """Display help screen."""
        self.clear_screen()
        print("=" * 60)
        print(" HELP & CONTROLS".center(60))
        print("=" * 60)
        print("\n Objective:")
        print(" Reveal all cells that don't contain mines.")
        print("\n Controls:")
        print(" • 'row col' or 'r c' - Reveal a cell")
        print(" • 'f row col' - Flag/unflag a cell")
        print(" • 'q' or 'quit' - Quit game")
        print(" • 'h' or 'help' - Show this screen")
        print("\n Symbols:")
        print(f" • {CELL_HIDDEN} - Hidden cell")
        print(f" • {CELL_FLAG} - Flagged (suspected mine)")
        print(f" • {CELL_MINE} - Mine (game over)")
        print(f" • 1-8 - Number of adjacent mines")
        print(f" • {CELL_EMPTY} - Empty (no adjacent mines)")
        print("\n Tips:")
        print(" • First click is always safe")
        print(" • Numbers show adjacent mine count")
        print(" • Right-click equivalent: use 'f r c'")
        print("=" * 60)
        input("\n Press Enter to continue...")

    def play_game(self):
        """Run one game session."""
        self.board = Board(self.rows, self.cols, self.num_mines)

        while not self.board.game_over:
            self.clear_screen()
            self.print_header()
            self.display_board()

            if self.board.first_click:
                print(" 👆 Click any cell to start! First click is safe.")

            print("\n Enter: 'row col' to reveal, 'f row col' to flag, 'h' for help")

            user_input = input(" > ")
            action, row, col = self.parse_input(user_input)

            if action == 'quit':
                return False
            elif action == 'help':
                self.show_help()
            elif action == 'flag':
                if row is not None:
                    self.board.toggle_flag(row, col)
            elif action == 'reveal':
                if row is not None:
                    self.board.reveal_cell(row, col)
            else:
                print(" Invalid input. Type 'h' for help.")
                time.sleep(1)

        # Game ended
        self.games_played += 1
        self.clear_screen()
        self.print_header()
        self.display_board()

        if self.board.won:
            self.games_won += 1
            elapsed = self.board.get_elapsed_time()
            print("\n" + "★" * 60)
            print(" 🎉 YOU WIN! 🎉".center(60))
            print("★" * 60)
            print(f"\n Time: {elapsed} seconds")
            print(f" Board: {self.rows}x{self.cols} with {self.num_mines} mines")
        else:
            print("\n" + "💥" * 30)
            print(" 💣 BOOM! GAME OVER 💣".center(60))
            print("💥" * 30)
            print("\n You hit a mine!")

        print("=" * 60)
        return True

    def run(self):
        """Main game loop with replay."""
        self.get_settings()

        while True:
            should_continue = self.play_game()

            if not should_continue:
                break

            print()
            again = input(" Play again? (y/n/s=settings): ").lower().strip()

            if again in ['s', 'settings']:
                self.get_settings()
            elif again not in ['y', 'yes', '']:
                break

        print("\n Thanks for playing Minesweeper! 👋\n")

# ===============================
# MAIN EXECUTION
# ===============================

def main():
    """Entry point."""
    game = MinesweeperGame()

    try:
        game.run()
    except KeyboardInterrupt:
        print("\n\n Game interrupted. Goodbye!\n")
    except Exception as e:
        print(f"\n Error: {e}\n")

if __name__ == "__main__":
    main()