import json
import time
from datetime import datetime
from typing import Dict
from config import STATS_FILE, SCORES_FILE
from utils import save_json, load_json, Colors

class StatsManager:
    def __init__(self):
        try:
            self.stats = load_json(STATS_FILE)
        except:
            self.stats = {"questions": {}, "players": {}, "achievements": {}}

    def record_answer(self, q_id: str, correct: bool, time_taken: float):
        if q_id not in self.stats["questions"]:
            self.stats["questions"][q_id] = {"asked": 0, "correct": 0, "avg_time": 0}

        q_stat = self.stats["questions"][q_id]
        q_stat["asked"] += 1
        if correct: q_stat["correct"] += 1
        # Running average
        q_stat["avg_time"] = (q_stat["avg_time"] * (q_stat["asked"]-1) + time_taken) / q_stat["asked"]
        self.save()

    def save_score(self, name: str, category: str, score: int, total: int, percent: float):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"{timestamp} | {name} | {category} | {score}/{total} | {percent:.1f}%\n"
        with open(SCORES_FILE, 'a', encoding='utf-8') as f:
            f.write(line)

        # Player stats
        if name not in self.stats["players"]:
            self.stats["players"][name] = {"games": 0, "best": 0, "total_score": 0}
        p = self.stats["players"][name]
        p["games"] += 1
        p["best"] = max(p["best"], percent)
        p["total_score"] += score
        self.check_achievements(name, score, total, percent)
        self.save()

    def check_achievements(self, name: str, score: int, total: int, percent: float):
        achievements = []
        if percent == 100: achievements.append("Perfect Score")
        if percent >= 90: achievements.append("Quiz Master")
        if score == total and total >= 10: achievements.append("Flawless Victory")

        if name not in self.stats["achievements"]:
            self.stats["achievements"][name] = []

        for ach in achievements:
            if ach not in self.stats["achievements"][name]:
                self.stats["achievements"][name].append(ach)
                print(f"{Colors.MAGENTA}Achievement Unlocked: {ach}!{Colors.END}")

    def save(self):
        save_json(STATS_FILE, self.stats)

    def get_weak_questions(self, limit: int = 5) -> list:
        """Return IDs of questions with <50% accuracy"""
        weak = []
        for q_id, data in self.stats["questions"].items():
            if data["asked"] >= 2:
                acc = data["correct"] / data["asked"]
                if acc < 0.5:
                    weak.append((q_id, acc))
        weak.sort(key=lambda x: x[1])
        return [q[0] for q in weak[:limit]]