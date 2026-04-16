import random
from typing import Dict, Tuple, List
from utils import Colors, timed_input
from config import SHUFFLE_MCQ_OPTIONS, QUESTION_TIME_LIMIT

class QuestionHandler:
    """Base handler. Returns (correct_bool, points_earned)"""

    @staticmethod
    def ask(question: Dict) -> Tuple[bool, int]:
        q_type = question['type']
        handlers = {
            'mcq': MCQHandler.ask,
            'true_false': TrueFalseHandler.ask,
            'fill_blank': FillBlankHandler.ask,
            'numeric': NumericHandler.ask,
            'multi_select': MultiSelectHandler.ask,
            'code_output': CodeOutputHandler.ask,
            'ordering': OrderingHandler.ask,
        }
        if q_type not in handlers:
            print(f"{Colors.RED}Unknown type: {q_type}{Colors.END}")
            return False, 0
        return handlers[q_type](question)

class MCQHandler:
    @staticmethod
    def ask(q: Dict, options_override: List[str] = None) -> Tuple[bool, int]:
        opts = options_override or q['options'].copy()
        if SHUFFLE_MCQ_OPTIONS and not options_override:
            random.shuffle(opts)

        print(f"\n{Colors.BOLD}{q['question']}{Colors.END}")
        for i, opt in enumerate(opts, 1):
            print(f" {i}. {opt}")

        correct = q['answer']
        correct_idx = opts.index(correct) + 1

        raw, timeout = timed_input(f"\nChoice (1-{len(opts)}): ", QUESTION_TIME_LIMIT)
        if timeout: return False, 0

        try:
            choice = int(raw)
            is_correct = (choice == correct_idx)
        except:
            is_correct = False

        return is_correct, q.get('points', 1)

class TrueFalseHandler:
    @staticmethod
    def ask(q: Dict) -> Tuple[bool, int]:
        print(f"\n{Colors.BOLD}{q['question']}{Colors.END}")
        print(" 1. True\n 2. False")

        raw, timeout = timed_input("\nChoice (1=True, 2=False): ", QUESTION_TIME_LIMIT)
        if timeout: return False, 0

        correct = 1 if q['answer'] else 2
        is_correct = (raw == str(correct))
        return is_correct, q.get('points', 1)

class FillBlankHandler:
    @staticmethod
    def ask(q: Dict) -> Tuple[bool, int]:
        print(f"\n{Colors.BOLD}{q['question']}{Colors.END}")
        raw, timeout = timed_input("Answer: ", QUESTION_TIME_LIMIT)
        if timeout: return False, 0

        correct = str(q['answer']).strip().lower()
        is_correct = (raw.strip().lower() == correct)
        return is_correct, q.get('points', 1)

class NumericHandler:
    @staticmethod
    def ask(q: Dict) -> Tuple[bool, int]:
        print(f"\n{Colors.BOLD}{q['question']}{Colors.END}")
        raw, timeout = timed_input("Answer (number): ", QUESTION_TIME_LIMIT)
        if timeout: return False, 0

        try:
            is_correct = abs(float(raw) - float(q['answer'])) < 0.001
        except:
            is_correct = False
        return is_correct, q.get('points', 1)

class MultiSelectHandler:
    @staticmethod
    def ask(q: Dict) -> Tuple[bool, int]:
        """New type: select all that apply"""
        opts = q['options'].copy()
        random.shuffle(opts)
        print(f"\n{Colors.BOLD}{q['question']}{Colors.END}")
        print(f"{Colors.YELLOW}Select all that apply. Enter numbers separated by space.{Colors.END}")
        for i, opt in enumerate(opts, 1):
            print(f" {i}. {opt}")

        raw, timeout = timed_input("\nChoices: ", QUESTION_TIME_LIMIT)
        if timeout: return False, 0

        try:
            chosen = set(int(x) for x in raw.split())
            correct_set = set(opts.index(ans) + 1 for ans in q['answer'])
            is_correct = (chosen == correct_set)
        except:
            is_correct = False
        return is_correct, q.get('points', 2)

class CodeOutputHandler:
    @staticmethod
    def ask(q: Dict) -> Tuple[bool, int]:
        """New type: show code, ask output"""
        print(f"\n{Colors.BOLD}What is the output of this code?{Colors.END}")
        print(f"{Colors.CYAN}{'─'*40}{Colors.END}")
        print(q['code'])
        print(f"{Colors.CYAN}{'─'*40}{Colors.END}")

        raw, timeout = timed_input("Output: ", QUESTION_TIME_LIMIT)
        if timeout: return False, 0

        is_correct = (raw.strip() == str(q['answer']).strip())
        return is_correct, q.get('points', 2)

class OrderingHandler:
    @staticmethod
    def ask(q: Dict) -> Tuple[bool, int]:
        """New type: put items in correct order"""
        items = q['items'].copy()
        random.shuffle(items)
        print(f"\n{Colors.BOLD}{q['question']}{Colors.END}")
        print(f"{Colors.YELLOW}Enter numbers in correct order, separated by space{Colors.END}")
        for i, item in enumerate(items, 1):
            print(f" {i}. {item}")

        raw, timeout = timed_input("\nOrder: ", QUESTION_TIME_LIMIT * 1.5) # More time
        if timeout: return False, 0

        try:
            user_order = [items[int(x)-1] for x in raw.split()]
            is_correct = (user_order == q['answer'])
        except:
            is_correct = False
        return is_correct, q.get('points', 3)