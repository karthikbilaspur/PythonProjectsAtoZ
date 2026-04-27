import random
import os
from collections import Counter

VALID_MOVES = ["rock", "paper", "scissors"]
EMOJI = {"rock": "🪨", "paper": "📄", "scissors": "✂️"}
STATS_FILE = "rps_stats.txt"

class SimpleAI:
    """AI that predicts your most frequent move and counters it"""
    def __init__(self):
        self.history = []
        self.load_history()

    def get_move(self):
        if len(self.history) < 2:
            return random.choice(VALID_MOVES)

        # Counter the most common move so far
        most_common = Counter(self.history).most_common(1)[0][0]
        counter = {"rock": "paper", "paper": "scissors", "scissors": "rock"}
        return counter[most_common]

    def record_move(self, human_move):
        self.history.append(human_move)
        self.save_history()

    def save_history(self):
        with open(STATS_FILE, "w") as f:
            f.write(",".join(self.history[-50:])) # keep last 50 to avoid huge files

    def load_history(self):
        if os.path.exists(STATS_FILE):
            with open(STATS_FILE, "r") as f:
                data = f.read().strip()
                if data:
                    self.history = data.split(",")

def get_winner(p1, p2):
    """Return 1 if p1 wins, 2 if p2 wins, 0 if tie"""
    if p1 == p2:
        return 0
    wins = {"rock": "scissors", "scissors": "paper", "paper": "rock"}
    return 1 if wins == p2 else 2

def get_player_move(player_name):
    """Ask a human player for a move with validation"""
    while True:
        move = input(f"{player_name}, choose rock, paper, or scissors: ").lower().strip()
        if move in VALID_MOVES:
            return move
        print("Invalid move. Type rock, paper, or scissors.")

def get_computer_move():
    """Pure random computer opponent"""
    return random.choice(VALID_MOVES)

def clear_screen():
    """Add spacing so Player 2 can't see Player 1's move"""
    print("\n" * 25)

def play_round(mode, ai=None):
    """Play one round based on mode: 'pvp', 'pvc', 'pva'"""
    if mode == "pvp":
        print("\n--- Human vs Human ---")
        p1_move = get_player_move("Player 1")
        clear_screen()
        p2_move = get_player_move("Player 2")
        clear_screen()

    elif mode == "pvc":
        print("\n--- Human vs Computer ---")
        p1_move = get_player_move("You")
        p2_move = get_computer_move()
        print(f"Computer chose: {p2_move} {EMOJI[p2_move]}")

    elif mode == "pva":
        print("\n--- Human vs AI ---")
        p1_move = get_player_move("You")
        p2_move = ai.get_move()
        ai.record_move(p1_move)
        print(f"AI chose: {p2_move} {EMOJI[p2_move]}")

    print(f"You played: {p1_move} {EMOJI[p1_move]}")

    result = get_winner(p1_move, p2_move)
    if result == 0:
        print("Result: Tie!")
    elif result == 1:
        winner = "Player 1" if mode == "pvp" else "You"
        print(f"Result: {winner} win!")
    else:
        winner = "Player 2" if mode == "pvp" else "Computer" if mode == "pvc" else "AI"
        print(f"Result: {winner} wins!")

    return result

def play_best_of_5(mode, ai=None):
    """First to 3 wins. Returns scores: you, opponent"""
    p1_score = 0
    p2_score = 0
    round_num = 1

    player2_name = "Player 2" if mode == "pvp" else "Computer" if mode == "pvc" else "AI"
    print(f"\n=== Best of 5: You vs {player2_name} ===")
    print("First to 3 wins!")

    while p1_score < 3 and p2_score < 3:
        print(f"\n--- Round {round_num} | Score: You {p1_score}-{p2_score} {player2_name} ---")
        result = play_round(mode, ai)

        if result == 1:
            p1_score += 1
        elif result == 2:
            p2_score += 1
        # ties don't change score

        round_num += 1

    print("\n" + "="*35)
    if p1_score == 3:
        winner = "Player 1" if mode == "pvp" else "You"
        print(f"{winner} win the match {p1_score}-{p2_score}!")
    else:
        print(f"{player2_name} wins the match {p2_score}-{p1_score}!")
    print("="*35)

    return p1_score, p2_score

def main():
    print("=== Rock Paper Scissors: Full Edition ===")
    ai = SimpleAI()
    total_matches = {"you": 0, "opponent": 0}

    while True:
        print("\nSelect mode:")
        print("1. Best of 5: Human vs Human")
        print("2. Best of 5: Human vs Computer")
        print("3. Best of 5: Human vs AI")
        print("4. Single round: Human vs Computer")
        print("5. Show stats")
        print("6. Reset AI memory")
        print("7. Quit")

        choice = input("Pick 1-7: ")

        if choice == "1":
            play_best_of_5("pvp")
        elif choice == "2":
            you, opp = play_best_of_5("pvc")
            if you > opp: total_matches["you"] += 1
            elif opp > you: total_matches["opponent"] += 1
        elif choice == "3":
            you, opp = play_best_of_5("pva", ai)
            if you > opp: total_matches["you"] += 1
            elif opp > you: total_matches["opponent"] += 1
        elif choice == "4":
            play_round("pvc")
        elif choice == "5":
            print(f"\nMatch Record -> You: {total_matches['you']} | Opponent: {total_matches['opponent']}")
            if ai.history:
                print(f"AI has learned from {len(ai.history)} of your moves")
                print(f"Your tendency: {dict(Counter(ai.history))}")
            else:
                print("AI has no memory yet. Play against it first!")
        elif choice == "6":
            ai.history = []
            if os.path.exists(STATS_FILE):
                os.remove(STATS_FILE)
            print("AI memory wiped. It's back to guessing.")
        elif choice == "7":
            print("GG! Thanks for playing!")
            break
        else:
            print("Invalid choice. Pick 1-7.")

if __name__ == "__main__":
    main()