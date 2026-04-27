import json
import random
import time
import os
import sys
from typing import Dict, List, Any

# ========== CONFIG ==========
JSON_FILE = "quiz_data.json"
SCORES_FILE = "scores.txt"
PASS_PERCENT = 60
QUESTION_TIME_LIMIT = 30 # seconds per question, 0 to disable
SHUFFLE_QUESTIONS = True
SHUFFLE_MCQ_OPTIONS = True
# ============================

class Colors:
    """ANSI color codes for terminal output"""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    CYAN = '\033[96m'
    BOLD = '\033[1m'
    END = '\033[0m'

    @staticmethod
    def disable():
        Colors.GREEN = Colors.RED = Colors.YELLOW = Colors.CYAN = Colors.BOLD = Colors.END = ''

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def load_quiz_data() -> Dict[str, Any]:
    """Load and validate quiz_data.json"""
    try:
        with open(JSON_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"{Colors.RED}Error: {JSON_FILE} not found in current directory.{Colors.END}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"{Colors.RED}Error: Invalid JSON in {JSON_FILE}: {e}{Colors.END}")
        sys.exit(1)

    # Basic validation
    if 'categories' not in data:
        print(f"{Colors.RED}Error: 'categories' key missing in JSON.{Colors.END}")
        sys.exit(1)

    return data

def save_score(name: str, category: str, score: int, total: int, percent: float):
    """Append score to scores.txt"""
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(SCORES_FILE, 'a', encoding='utf-8') as f:
        f.write(f"{timestamp} | {name} | {category} | {score}/{total} | {percent:.1f}%\n")

def show_high_scores():
    """Display last 5 scores from file"""
    if not os.path.exists(SCORES_FILE):
        print("No scores recorded yet.")
        return

    print(f"\n{Colors.BOLD}Recent Scores:{Colors.END}")
    with open(SCORES_FILE, 'r', encoding='utf-8') as f:
        lines = f.readlines()[-5:]
        for line in lines:
            print(f" {line.strip()}")
    print()

def get_timed_input(prompt: str, timeout: int) -> str:
    """Get input with timeout. Returns empty string if time runs out."""
    if timeout <= 0:
        return input(prompt).strip()

    print(f"{Colors.YELLOW}You have {timeout} seconds:{Colors.END}")
    start = time.time()
    answer = input(prompt).strip()
    elapsed = time.time() - start

    if elapsed > timeout:
        print(f"{Colors.RED}Time's up!{Colors.END}")
        return ""
    return answer

def ask_mcq(question: Dict) -> bool:
    """Handle multiple choice question. Returns True if correct."""
    options = question['options'].copy()
    if SHUFFLE_MCQ_OPTIONS:
        random.shuffle(options)

    print(f"\n{Colors.BOLD}{question['question']}{Colors.END}")
    for i, opt in enumerate(options, 1):
        print(f" {i}. {opt}")

    correct_answer = question['answer']
    correct_idx = options.index(correct_answer) + 1

    while True:
        raw = get_timed_input(f"\nYour choice (1-{len(options)}): ", QUESTION_TIME_LIMIT)
        if raw == "":
            return False
        try:
            choice = int(raw)
            if 1 <= choice <= len(options):
                break
            else:
                print(f"{Colors.YELLOW}Enter a number between 1 and {len(options)}.{Colors.END}")
        except ValueError:
            print(f"{Colors.YELLOW}Please enter a number.{Colors.END}")

    is_correct = (choice == correct_idx)
    if is_correct:
        print(f"{Colors.GREEN}Correct!{Colors.END}")
    else:
        print(f"{Colors.RED}Wrong. Correct answer: {correct_answer}{Colors.END}")
    return is_correct

def ask_true_false(question: Dict) -> bool:
    """Handle true/false question. Returns True if correct."""
    print(f"\n{Colors.BOLD}{question['question']}{Colors.END}")
    print(" 1. True\n 2. False")

    correct_bool = question['answer'] # True or False
    correct_choice = 1 if correct_bool else 2

    while True:
        raw = get_timed_input("\nYour choice (1=True, 2=False): ", QUESTION_TIME_LIMIT)
        if raw == "":
            return False
        if raw in ['1', '2']:
            choice = int(raw)
            break
        print(f"{Colors.YELLOW}Enter 1 or 2.{Colors.END}")

    is_correct = (choice == correct_choice)
    if is_correct:
        print(f"{Colors.GREEN}Correct!{Colors.END}")
    else:
        correct_str = "True" if correct_bool else "False"
        print(f"{Colors.RED}Wrong. Correct answer: {correct_str}{Colors.END}")
    return is_correct

def ask_fill_blank(question: Dict) -> bool:
    """Handle fill in the blank. Case-insensitive check."""
    print(f"\n{Colors.BOLD}{question['question']}{Colors.END}")
    raw = get_timed_input("Your answer: ", QUESTION_TIME_LIMIT)
    if raw == "":
        return False

    correct = str(question['answer']).strip().lower()
    user_ans = raw.strip().lower()
    is_correct = (user_ans == correct)

    if is_correct:
        print(f"{Colors.GREEN}Correct!{Colors.END}")
    else:
        print(f"{Colors.RED}Wrong. Correct answer: {question['answer']}{Colors.END}")
    return is_correct

def ask_numeric(question: Dict) -> bool:
    """Handle numeric answer question."""
    print(f"\n{Colors.BOLD}{question['question']}{Colors.END}")

    while True:
        raw = get_timed_input("Your answer (number): ", QUESTION_TIME_LIMIT)
        if raw == "":
            return False
        try:
            user_ans = float(raw)
            break
        except ValueError:
            print(f"{Colors.YELLOW}Please enter a valid number.{Colors.END}")

    correct = float(question['answer'])
    # Allow small floating point tolerance
    is_correct = abs(user_ans - correct) < 0.001

    if is_correct:
        print(f"{Colors.GREEN}Correct!{Colors.END}")
    else:
        print(f"{Colors.RED}Wrong. Correct answer: {question['answer']}{Colors.END}")
    return is_correct

def run_quiz(questions: List[Dict], category_name: str, player_name: str):
    """Main quiz loop for a set of questions"""
    if SHUFFLE_QUESTIONS:
        random.shuffle(questions)

    total_points = sum(q.get('points', 1) for q in questions)
    score = 0
    correct_count = 0
    start_time = time.time()

    for idx, q in enumerate(questions, 1):
        clear_screen()
        print(f"{Colors.CYAN}{Colors.BOLD}Category: {category_name}{Colors.END}")
        print(f"Player: {player_name} | Question {idx}/{len(questions)} | Score: {score}/{total_points}")
        print("-" * 50)

        q_type = q['type']
        if q_type == 'mcq':
            correct = ask_mcq(q)
        elif q_type == 'true_false':
            correct = ask_true_false(q)
        elif q_type == 'fill_blank':
            correct = ask_fill_blank(q)
        elif q_type == 'numeric':
            correct = ask_numeric(q)
        else:
            print(f"{Colors.RED}Unknown question type: {q_type}. Skipping.{Colors.END}")
            time.sleep(1.5)
            continue

        points = q.get('points', 1)
        if correct:
            score += points
            correct_count += 1

        # Show explanation if available
        if 'explanation' in q:
            print(f"{Colors.YELLOW}Explanation: {q['explanation']}{Colors.END}")

        input(f"\n{Colors.CYAN}Press Enter for next question...{Colors.END}")

    # Final stats
    elapsed = time.time() - start_time
    percent = (score / total_points * 100) if total_points > 0 else 0
    passed = percent >= PASS_PERCENT

    clear_screen()
    print(f"{Colors.BOLD}{'='*15} QUIZ COMPLETE {'='*15}{Colors.END}")
    print(f"Player: {player_name}")
    print(f"Category: {category_name}")
    print(f"Correct: {correct_count}/{len(questions)}")
    print(f"Score: {score}/{total_points} points")
    print(f"Accuracy: {percent:.1f}%")
    print(f"Time: {elapsed:.1f} seconds")
    print(f"Result: {Colors.GREEN + 'PASS' if passed else Colors.RED + 'FAIL'}{Colors.END}")
    print("="*47)

    save_score(player_name, category_name, score, total_points, percent)

def select_category(data: Dict) -> tuple:
    """Let user pick a category. Returns (category_key, category_dict)"""
    categories = data['categories']
    cat_list = list(categories.items())

    print(f"\n{Colors.BOLD}Select a category:{Colors.END}")
    for i, (key, cat) in enumerate(cat_list, 1):
        q_count = len(cat['questions'])
        print(f" {i}. {cat['name']} ({q_count} questions)")
        print(f" {cat['description']}")

    while True:
        try:
            choice = int(input(f"\nEnter choice (1-{len(cat_list)}): "))
            if 1 <= choice <= len(cat_list):
                return cat_list[choice - 1]
            else:
                print(f"{Colors.YELLOW}Invalid choice.{Colors.END}")
        except ValueError:
            print(f"{Colors.YELLOW}Please enter a number.{Colors.END}")

def main_menu():
    """Main program loop"""
    # Windows CMD doesn't support ANSI by default
    if os.name == 'nt':
        os.system('color')

    data = load_quiz_data()
    total_q = data['metadata']['total_questions']

    while True:
        clear_screen()
        print(f"{Colors.BOLD}{Colors.CYAN}")
        print(" ____ _ _ _ ")
        print(" | _ \\ _ _(_) ____ | _(_) ____ ")
        print(" | |_) | | | | |_ / | |/ / |_ / ")
        print(" | __/| |_| | |/ / | <| |/ / ")
        print(" |_| \\__,_|_/___| |_|\\_\\_/___| ")
        print(f"{Colors.END}")
        print(f" Medium Level Quiz App v1.0")
        print(f" {total_q} questions loaded")
        print("\n1. Start Quiz")
        print("2. View High Scores")
        print("3. Quiz Rules")
        print("4. Exit")

        choice = input("\nSelect option: ").strip()

        if choice == '1':
            player = input("Enter your name: ").strip() or "Anonymous"
            cat_key, cat_data = select_category(data)
            run_quiz(cat_data['questions'], cat_data['name'], player)
            input(f"\n{Colors.CYAN}Press Enter to return to menu...{Colors.END}")

        elif choice == '2':
            clear_screen()
            show_high_scores()
            input(f"{Colors.CYAN}Press Enter to return to menu...{Colors.END}")

        elif choice == '3':
            clear_screen()
            print(f"{Colors.BOLD}Quiz Rules:{Colors.END}")
            print(f"1. Each question is worth the points shown.")
            print(f"2. You need {PASS_PERCENT}% to pass.")
            if QUESTION_TIME_LIMIT > 0:
                print(f"3. You have {QUESTION_TIME_LIMIT} seconds per question.")
            else:
                print("3. No time limit. Take your time.")
            print("4. True/False: enter 1 or 2. MCQ: enter option number.")
            print("5. Fill-blank and numeric: type your answer directly.")
            print("6. Explanations shown after each question to help you learn.")
            input(f"\n{Colors.CYAN}Press Enter to return to menu...{Colors.END}")

        elif choice == '4':
            print(f"{Colors.CYAN}Thanks for playing!{Colors.END}")
            break

        else:
            print(f"{Colors.YELLOW}Invalid option.{Colors.END}")
            time.sleep(1)

if __name__ == "__main__":
    try:
        main_menu()
    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}Quiz interrupted. Goodbye!{Colors.END}")
        sys.exit(0)
        