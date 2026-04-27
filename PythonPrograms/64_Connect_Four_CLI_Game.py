#!/usr/bin/env python3
"""
Connect Four CLI
7x6 grid, 2-player or vs AI, with animations
"""

import random
import time
import os
import sys

# ===============================
# CONFIG
# ===============================

ROWS = 6
COLS = 7
EMPTY = '⚪'
P1 = '🔴'
P2 = '🟡'
WIN_COUNT = 4

# ===============================
# BOARD
# ===============================

class Board:
    def __init__(self):
        self.grid = [[EMPTY for _ in range(COLS)] for _ in range(ROWS)]
        self.last_move = None

    def drop(self, col, piece):
        """Drop piece in column. Returns row or -1 if full."""
        if col < 0 or col >= COLS:
            return -1
        for r in range(ROWS - 1, -1, -1):
            if self.grid[r][col] == EMPTY:
                self.grid[r][col] = piece
                self.last_move = (r, col)
                return r
        return -1

    def valid_move(self, col):
        return 0 <= col < COLS and self.grid[0][col] == EMPTY

    def is_full(self):
        return all(self.grid[0][c]!= EMPTY for c in range(COLS))

    def check_win(self, piece):
        """Check horizontal, vertical, and both diagonals."""
        # Horizontal
        for r in range(ROWS):
            for c in range(COLS - 3):
                if all(self.grid[r][c+i] == piece for i in range(4)):
                    return True
        # Vertical
        for r in range(ROWS - 3):
            for c in range(COLS):
                if all(self.grid[r+i][c] == piece for i in range(4)):
                    return True
        # Diagonal \
        for r in range(ROWS - 3):
            for c in range(COLS - 3):
                if all(self.grid[r+i][c+i] == piece for i in range(4)):
                    return True
        # Diagonal /
        for r in range(3, ROWS):
            for c in range(COLS - 3):
                if all(self.grid[r-i][c+i] == piece for i in range(4)):
                    return True
        return False

    def get_valid_cols(self):
        return [c for c in range(COLS) if self.valid_move(c)]

    def copy(self):
        new = Board()
        new.grid = [row[:] for row in self.grid]
        return new

# ===============================
# AI PLAYER
# ===============================

class AI:
    def __init__(self, piece, opponent):
        self.piece = piece
        self.opp = opponent

    def choose_col(self, board):
        """Strategy: win > block > center > random"""
        valid = board.get_valid_cols()

        # 1. Win if possible
        for col in valid:
            test = board.copy()
            test.drop(col, self.piece)
            if test.check_win(self.piece):
                return col

        # 2. Block opponent
        for col in valid:
            test = board.copy()
            test.drop(col, self.opp)
            if test.check_win(self.opp):
                return col

        # 3. Prefer center
        center = COLS // 2
        for offset in [0, -1, 1, -2, 2]:
            if center + offset in valid:
                return center + offset

        return random.choice(valid) if valid else -1

# ===============================
# GAME
# ===============================

class ConnectFour:
    def __init__(self):
        self.board = Board()
        self.current = P1
        self.p1_name = "Player 1"
        self.p2_name = "Player 2"
        self.vs_ai = False
        self.ai = None
        self.p1_wins = 0
        self.p2_wins = 0
        self.draws = 0
        self.games = 0

    def clear(self):
        os.system('cls' if os.name == 'nt' else 'clear')

    def header(self):
        print("=" * 60)
        print(" 🎯 CONNECT FOUR 🎯".center(60))
        print("=" * 60)
        mode = "vs Computer" if self.vs_ai else "2-Player"
        print(f" Mode: {mode} | Games: {self.games}")
        print(f" {P1} {self.p1_name}: {self.p1_wins} | {P2} {self.p2_name}: {self.p2_wins} | Draws: {self.draws}")
        print("-" * 60)

    def draw_board(self):
        """Display board with column numbers."""
        print("\n ", end="")
        for c in range(COLS):
            print(f" {c+1} ", end="")
        print()
        print(" ┌" + "───" * COLS + "┐")

        for r in range(ROWS):
            print(" │", end="")
            for c in range(COLS):
                cell = self.board.grid[r][c]
                if self.board.last_move == (r, c):
                    print(f"[{cell}]", end="")
                else:
                    print(f" {cell} ", end="")
            print("│")

        print(" └" + "───" * COLS + "┘\n")

    def animate_drop(self, col, piece):
        """Show piece falling animation."""
        if not self.board.valid_move(col):
            return

        # Find landing row
        land_row = -1
        for r in range(ROWS - 1, -1, -1):
            if self.board.grid[r][col] == EMPTY:
                land_row = r
                break

        # Animate
        for r in range(land_row + 1):
            self.clear()
            self.header()

            temp = Board()
            temp.grid = [row[:] for row in self.board.grid]
            temp.grid[r][col] = piece

            print("\n ", end="")
            for c in range(COLS):
                print(f" {c+1} ", end="")
            print()
            print(" ┌" + "───" * COLS + "┐")

            for row in range(ROWS):
                print(" │", end="")
                for c in range(COLS):
                    print(f" {temp.grid[row][c]} ", end="")
                print("│")

            print(" └" + "───" * COLS + "┘\n")
            name = self.p1_name if piece == P1 else self.p2_name
            print(f" {name} dropping...")
            time.sleep(0.07)

    def setup(self):
        """Choose game mode and names."""
        self.clear()
        self.header()
        print("\n 1. 2-Player Mode")
        print(" 2. vs Computer")

        choice = input("\n Select mode (1-2): ").strip()

        if choice == '2':
            self.vs_ai = True
            self.p1_name = input(" Your name: ").strip() or "Player"
            self.p2_name = "Computer"
            self.ai = AI(P2, P1)
        else:
            self.vs_ai = False
            self.p1_name = input(" Player 1: ").strip() or "Player 1"
            self.p2_name = input(" Player 2: ").strip() or "Player 2"

    def get_move(self):
        """Get column from current player."""
        while True:
            self.clear()
            self.header()
            self.draw_board()

            name = self.p1_name if self.current == P1 else self.p2_name
            print(f" {self.current} {name}'s turn")
            print(f" Enter column 1-{COLS} or 'q' to quit")

            # AI turn
            if self.vs_ai and self.current == P2:
                print("\n Computer thinking...")
                time.sleep(0.6)
                col = self.ai.choose_col(self.board)
                print(f" Computer chooses {col + 1}")
                time.sleep(0.7)
                return col

            move = input(" > ").strip().lower()

            if move in ['q', 'quit']:
                return -1

            try:
                col = int(move) - 1
                if 0 <= col < COLS:
                    if self.board.valid_move(col):
                        return col
                    else:
                        print(" Column full!")
                        time.sleep(1)
                else:
                    print(f" Enter 1-{COLS}")
                    time.sleep(1)
            except ValueError:
                print(" Invalid input")
                time.sleep(1)

    def play_round(self):
        """Play one full game."""
        self.board = Board()
        self.current = P1
        winner = None

        while True:
            col = self.get_move()

            if col == -1: # quit
                return None

            self.animate_drop(col, self.current)
            self.board.drop(col, self.current)

            # Check win
            if self.board.check_win(self.current):
                winner = self.current
                break

            # Check draw
            if self.board.is_full():
                winner = 'draw'
                break

            # Switch player
            self.current = P2 if self.current == P1 else P1

        # Game over screen
        self.games += 1
        self.clear()
        self.header()
        self.draw_board()

        if winner == 'draw':
            self.draws += 1
            print("\n" + "=" * 60)
            print(" 🤝 IT'S A DRAW! 🤝".center(60))
            print("=" * 60)
        else:
            if winner == P1:
                self.p1_wins += 1
            else:
                self.p2_wins += 1

            name = self.p1_name if winner == P1 else self.p2_name
            print("\n" + "★" * 60)
            print(f" 🎉 {winner} {name} WINS! 🎉".center(60))
            print("★" * 60)

        print("=" * 60)
        return winner

    def run(self):
        """Main loop with replay."""
        self.setup()

        while True:
            result = self.play_round()

            if result is None:
                break

            print()
            again = input(" Play again? (y/n): ").lower().strip()
            if again not in ['y', 'yes', '']:
                break

        # Final stats
        self.clear()
        print("\n" + "=" * 60)
        print(" FINAL SCORE".center(60))
        print("=" * 60)
        print(f"\n Total Games: {self.games}")
        print(f" {P1} {self.p1_name}: {self.p1_wins}")
        print(f" {P2} {self.p2_name}: {self.p2_wins}")
        print(f" Draws: {self.draws}")