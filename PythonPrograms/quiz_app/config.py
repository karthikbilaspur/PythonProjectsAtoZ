# ========== CONFIG ==========
APP_NAME = "QuizMaster"
VERSION = "2.0"

# Paths
QUESTIONS_DIR = "questions"
DATA_DIR = "data"
SCORES_FILE = f"{DATA_DIR}/scores.txt"
STATS_FILE = f"{DATA_DIR}/stats.json"
SAVE_FILE = f"{DATA_DIR}/save_state.json"

# Gameplay
PASS_PERCENT = 60
QUESTION_TIME_LIMIT = 30 # 0 to disable
SHUFFLE_QUESTIONS = True
SHUFFLE_MCQ_OPTIONS = True
ENABLE_NEGATIVE_MARKING = False
NEGATIVE_POINTS = -0.5

# Lifelines - number available per quiz
LIFELINES = {
    "fifty_fifty": 1,
    "skip": 1,
    "freeze_time": 1,
    "hint": 2
}

# Sound - set to False to disable
ENABLE_SOUND = True
# ============================