import time
import random
from typing import List, Dict
from utils import Colors, clear_screen, play_sound
from question_types import QuestionHandler
from lifelines import LifelineManager
from stats_manager import StatsManager
from config import PASS_PERCENT, ENABLE_NEGATIVE_MARKING, NEGATIVE_POINTS, LIFELINES

class QuizEngine:
    def __init__(self, questions: List[Dict], category: str, player: str):
        self.questions = questions
        self.category = category
        self.player = player
        self.score = 0
        self.correct_count = 0
        self.streak = 0
        self.max_streak = 0
        self.lifelines = LifelineManager(LIFELINES)
        self.stats = StatsManager()

    def run(self):
        random.shuffle(self.questions)
        start_time = time.time()

        for idx, q in enumerate(self.questions, 1):
            if not self.ask_question(q, idx):
                continue # Skipped

        self.show_results(time.time() - start_time)

    def ask_question(self, q: Dict, idx: int) -> bool:
        clear_screen()
        print(f"{Colors.CYAN}{Colors.BOLD}{self.category} | Q{idx}/{len(self.questions)} | Score: {self.score} | Streak: {self.streak}{Colors.END}")
        print("─" * 60)

        # Lifeline option
        if any(self.lifelines.available.values()):
            use = input(f"{Colors.MAGENTA}Use lifeline? (y/n): {Colors.END}").lower()
            if use == 'y':
                if self.handle_lifeline(q):
                    return False # Question skipped

        q_start = time.time()

        # Handle question
        if q['type'] == 'mcq' and hasattr(self, '_fifty_fifty_opts'):
            correct, points = QuestionHandler.ask({**q, 'options': self._fifty_fifty_opts})
            del self._fifty_fifty_opts
        else:
            correct, points = QuestionHandler.ask(q)

        elapsed = time.time() - q_start
        self.stats.record_answer(q['id'], correct, elapsed)

        if correct:
            self.score += points
            self.correct_count += 1
            self.streak += 1
            self.max_streak = max(self.max_streak, self.streak)
            print(f"{Colors.GREEN}Correct! +{points} points{Colors.END}")
            play_sound(True)
        else:
            if ENABLE_NEGATIVE_MARKING:
                self.score += NEGATIVE_POINTS
                print(f"{Colors.RED}Wrong. {NEGATIVE_POINTS} points{Colors.END}")
            else:
                print(f"{Colors.RED}Wrong. Correct: {q['answer']}{Colors.END}")
            self.streak = 0
            play_sound(False)

        if 'explanation' in q:
            print(f"{Colors.YELLOW}Explanation: {q['explanation']}{Colors.END}")

        input(f"\n{Colors.CYAN}Press Enter...{Colors.END}")
        return True

    def handle_lifeline(self, q: Dict) -> bool:
        choice = self.lifelines.show_menu()
        if choice == '1' and q['type'] == 'mcq':
            opts = self.lifelines.use_fifty_fifty(q)
            if opts:
                self._fifty_fifty_opts = opts
                print(f"{Colors.MAGENTA}50/50 used! Two options removed.{Colors.END}")
        elif choice == '2':
            return self.lifelines.use_skip()
        elif choice == '3':
            if self.lifelines.use_freeze_time():
                global QUESTION_TIME_LIMIT
                QUESTION_TIME_LIMIT = 0
        elif choice == '4':
            hint = self.lifelines.use_hint(q)
            if hint: print(f"{Colors.MAGENTA}Hint: {hint}{Colors.END}")
        return False

    def show_results(self, elapsed: float):
        total_possible = sum(q.get('points', 1) for q in self.questions)
        percent = (self.score / total_possible * 100) if total_possible else 0

        clear_screen()
        print(f"{Colors.BOLD}{'='*20} RESULTS {'='*20}{Colors.END}")
        print(f"Player: {self.player}")
        print(f"Score: {self.score}/{total_possible} ({percent:.1f}%)")
        print(f"Correct: {self.correct_count}/{len(self.questions)}")
        print(f"Max Streak: {self.max_streak}")
        print(f"Time: {elapsed:.1f}s")
        print(f"Result: {Colors.GREEN + 'PASS' if percent >= PASS_PERCENT else Colors.RED + 'FAIL'}{Colors.END}")

        self.stats.save_score(self.player, self.category, self.score, total_possible, percent)