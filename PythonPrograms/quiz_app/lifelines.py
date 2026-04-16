import random
from typing import Dict, List
from utils import Colors

class LifelineManager:
    def __init__(self, config: Dict):
        self.available = config.copy()
        self.used = {k: 0 for k in config}

    def show_menu(self) -> str:
        print(f"\n{Colors.MAGENTA}Lifelines:{Colors.END}")
        for i, (name, count) in enumerate(self.available.items(), 1):
            if count > 0:
                print(f" {i}. {name.replace('_', ' ').title()} ({count} left)")
        print(" 0. Cancel")
        return input("Use lifeline: ").strip()

    def use_fifty_fifty(self, question: Dict) -> List[str]:
        if question['type']!= 'mcq': return []
        if self.available['fifty_fifty'] <= 0: return []

        self.available['fifty_fifty'] -= 1
        correct = question['answer']
        wrong = [o for o in question['options'] if o!= correct]
        keep_wrong = random.choice(wrong)
        return [correct, keep_wrong]

    def use_skip(self) -> bool:
        if self.available['skip'] <= 0: return False
        self.available['skip'] -= 1
        print(f"{Colors.YELLOW}Question skipped!{Colors.END}")
        return True

    def use_hint(self, question: Dict) -> str:
        if self.available['hint'] <= 0: return ""
        self.available['hint'] -= 1
        return question.get('hint', 'No hint available.')

    def use_freeze_time(self) -> bool:
        if self.available['freeze_time'] <= 0: return False
        self.available['freeze_time'] -= 1
        print(f"{Colors.CYAN}Time frozen for this question!{Colors.END}")
        return True