import os
import sys
from typing import List
from config import QUESTIONS_DIR, APP_NAME, VERSION
from utils import clear_screen, Colors, ensure_data_dir, load_json
from quiz_engine import QuizEngine
from stats_manager import StatsManager

def list_decks() -> List[str]:
    """Return all.json files in questions/ folder"""
    files = [f for f in os.listdir(QUESTIONS_DIR) if f.endswith('.json')]
    return files

def load_deck(filename: str) -> dict:
    path = os.path.join(QUESTIONS_DIR, filename)
    try:
        return load_json(path)
    except Exception as e:
        print(f"{Colors.RED}Error loading {filename}: {e}{Colors.END}")
        return None

def select_deck() -> dict:
    decks = list_decks()
    if not decks:
        print(f"{Colors.RED}No question decks found in {QUESTIONS_DIR}/{Colors.END}")
        sys.exit(1)

    print(f"\n{Colors.BOLD}Select Question Deck:{Colors.END}")
    for i, deck in enumerate(decks, 1):
        data = load_deck(deck)
        if data:
            name = data.get('name', deck)
            count = len(data.get('questions', []))
            print(f" {i}. {name} ({count} questions)")

    while True:
        try:
            choice = int(input(f"\nChoice (1-{len(decks)}): "))
            if 1 <= choice <= len(decks):
                return load_deck(decks[choice-1])
        except:
            print(f"{Colors.YELLOW}Invalid choice.{Colors.END}")

def hot_seat_mode():
    """2 player alternating mode"""
    clear_screen()
    print(f"{Colors.BOLD}Hot-Seat Mode: 2 Players{Colors.END}")
    p1 = input("Player 1 name: ").strip() or "Player 1"
    p2 = input("Player 2 name: ").strip() or "Player 2"
    deck = select_deck()
    questions = deck['questions'].copy()
    random.shuffle(questions)

    mid = len(questions) // 2
    q1, q2 = questions[:mid], questions[mid:]

    print(f"\n{Colors.CYAN}{p1}'s turn!{Colors.END}")
    input("Press Enter...")
    QuizEngine(q1, deck['name'], p1).run()

    print(f"\n{Colors.CYAN}{p2}'s turn!{Colors.END}")
    input("Press Enter...")
    QuizEngine(q2, deck['name'], p2).run()

def main_menu():
    ensure_data_dir()

    while True:
        clear_screen()
        print(f"{Colors.BOLD}{Colors.CYAN}{APP_NAME} v{VERSION}{Colors.END}")
        print("1. Single Player Quiz")
        print("2. Hot-Seat Mode (2P)")
        print("3. View Stats & Achievements")
        print("4. Practice Weak Questions")
        print("5. Exit")

        choice = input("\nSelect: ").strip()

        if choice == '1':
            player = input("Your name: ").strip() or "Anonymous"
            deck = select_deck()
            QuizEngine(deck['questions'], deck['name'], player).run()
            input(f"\n{Colors.CYAN}Press Enter...{Colors.END}")

        elif choice == '2':
            hot_seat_mode()
            input(f"\n{Colors.CYAN}Press Enter...{Colors.END}")

        elif choice == '3':
            stats = StatsManager()
            print(f"\n{Colors.BOLD}Top Players:{Colors.END}")
            for name, data in stats.stats.get('players', {}).items():
                print(f" {name}: {data['games']} games, Best: {data['best']:.1f}%")
            input(f"\n{Colors.CYAN}Press Enter...{Colors.END}")

        elif choice == '4':
            stats = StatsManager()
            weak_ids = stats.get_weak_questions()
            if not weak_ids:
                print("No weak questions yet. Play more!")
            else:
                print(f"Found {len(weak_ids)} questions to practice")
                # You would load full questions by ID here and run quiz
            input(f"\n{Colors.CYAN}Press Enter...{Colors.END}")

        elif choice == '5':
            print(f"{Colors.CYAN}Thanks for playing!{Colors.END}")
            break

if __name__ == "__main__":
    try:
        import random # needed for hot_seat
        main_menu()
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Goodbye!{Colors.END}")