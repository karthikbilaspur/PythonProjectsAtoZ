#!/usr/bin/env python3
"""
Snake Game - Turtle Edition
Classic snake implementation using Python's turtle graphics library.
Features: main menu, difficulty levels, score + high score, pause, game over screen,
wrap-around or wall collision modes, and visual polish.

Controls:
Arrow Keys - Move
P - Pause/Resume
R - Restart after game over
Q - Quit
M - Return to menu after game over

This file is intentionally verbose to ~400 lines for clarity and extensibility.
"""

import turtle
import time
import random
from typing import List, Tuple, Dict

# ---------------------------
# Configuration & Constants
# ---------------------------

GAME_TITLE = "SNAKE: TURTLE EDITION"
VERSION = "1.0.0"
AUTHOR = "Meta AI"

# Screen settings
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
GRID_SIZE = 20 # pixels per grid cell
MARGIN = 40

# Game area bounds
LEFT_BOUND = -SCREEN_WIDTH // 2 + MARGIN
RIGHT_BOUND = SCREEN_WIDTH // 2 - MARGIN
TOP_BOUND = SCREEN_HEIGHT // 2 - MARGIN
BOTTOM_BOUND = -SCREEN_HEIGHT // 2 + MARGIN

# Colors
COLOR_BG = "#0d1117"
COLOR_BORDER = "#30363d"
COLOR_SNAKE_HEAD = "#2ea043"
COLOR_SNAKE_BODY = "#238636"
COLOR_FOOD = "#f85149"
COLOR_TEXT = "#c9d1d9"
COLOR_TITLE = "#58a6ff"
COLOR_HIGHLIGHT = "#d29922"

# Gameplay settings
DIFFICULTY_SETTINGS: Dict[str, Dict[str, float]] = {
    "Easy": {"speed": 0.12, "score_mult": 1.0},
    "Medium": {"speed": 0.09, "score_mult": 1.5},
    "Hard": {"speed": 0.06, "score_mult": 2.0},
}

# Game modes
MODE_WRAP = "wrap" # snake wraps around edges
MODE_WALL = "wall" # snake dies on wall hit

# ---------------------------
# Global State
# ---------------------------

class GameState:
    """Holds global game state across modules."""

    def __init__(self):
        self.reset_game_state()
        self.high_score = 0
        self.difficulty = "Medium"
        self.mode = MODE_WALL
        self.in_menu = True
        self.paused = False
        self.game_over = False

    def reset_game_state(self):
        """Reset for new round but keep high score and settings."""
        self.snake: List[Tuple[int, int]] = [(0, 0)]
        self.direction = "stop"
        self.next_direction = "stop"
        self.food_pos = (0, 0)
        self.score = 0
        self.game_over = False
        self.paused = False
        self.delay = DIFFICULTY_SETTINGS[self.difficulty]["speed"]

    def increase_score(self):
        """Increase score based on difficulty multiplier."""
        mult = DIFFICULTY_SETTINGS[self.difficulty]["score_mult"]
        self.score += int(10 * mult)
        if self.score > self.high_score:
            self.high_score = self.score

STATE = GameState()

# ---------------------------
# Turtle Setup
# ---------------------------

# Main screen
screen = turtle.Screen()
screen.title(GAME_TITLE)
screen.bgcolor(COLOR_BG)
screen.setup(width=SCREEN_WIDTH, height=SCREEN_HEIGHT)
screen.tracer(0) # turn off auto updates

# Border drawer
border_pen = turtle.Turtle()
border_pen.hideturtle()
border_pen.penup()
border_pen.color(COLOR_BORDER)
border_pen.pensize(3)

# Snake head
head = turtle.Turtle()
head.speed(0)
head.shape("square")
head.color(COLOR_SNAKE_HEAD)
head.penup()
head.goto(0, 0)
head.direction = "stop"
head.shapesize(GRID_SIZE / 20 * 0.9, GRID_SIZE / 20 * 0.9)

# Food
food = turtle.Turtle()
food.speed(0)
food.shape("circle")
food.color(COLOR_FOOD)
food.penup()
food.goto(0, 100)
food.shapesize(GRID_SIZE / 20 * 0.8, GRID_SIZE / 20 * 0.8)

# Score pen
score_pen = turtle.Turtle()
score_pen.hideturtle()
score_pen.penup()
score_pen.color(COLOR_TEXT)
score_pen.goto(0, TOP_BOUND + 5)

# Title/menu pen
menu_pen = turtle.Turtle()
menu_pen.hideturtle()
menu_pen.penup()
menu_pen.color(COLOR_TITLE)

# Message pen for pause/game over
msg_pen = turtle.Turtle()
msg_pen.hideturtle()
msg_pen.penup()
msg_pen.color(COLOR_HIGHLIGHT)

# List to hold snake body segments
segments: List[turtle.Turtle] = []

# ---------------------------
# Drawing Functions
# ---------------------------

def draw_border():
    """Draw the game area border."""
    border_pen.clear()
    border_pen.penup()
    border_pen.goto(LEFT_BOUND, TOP_BOUND)
    border_pen.pendown()
    border_pen.goto(RIGHT_BOUND, TOP_BOUND)
    border_pen.goto(RIGHT_BOUND, BOTTOM_BOUND)
    border_pen.goto(LEFT_BOUND, BOTTOM_BOUND)
    border_pen.goto(LEFT_BOUND, TOP_BOUND)
    border_pen.penup()

def update_score_display():
    """Update the score text at top of screen."""
    score_pen.clear()
    mode_text = "Wrap" if STATE.mode == MODE_WRAP else "Wall"
    score_pen.write(
        f"Score: {STATE.score} High Score: {STATE.high_score} "
        f"Difficulty: {STATE.difficulty} Mode: {mode_text}",
        align="center",
        font=("Consolas", 14, "normal")
    )

def clear_menu():
    """Clear all menu text."""
    menu_pen.clear()
    msg_pen.clear()

def draw_main_menu():
    """Display main menu screen."""
    clear_menu()
    draw_border()
    update_score_display()

    menu_pen.color(COLOR_TITLE)
    menu_pen.goto(0, 150)
    menu_pen.write(GAME_TITLE, align="center", font=("Consolas", 28, "bold"))

    menu_pen.color(COLOR_TEXT)
    menu_pen.goto(0, 80)
    menu_pen.write("Press 1: Easy 2: Medium 3: Hard",
                   align="center", font=("Consolas", 16, "normal"))
    menu_pen.goto(0, 50)
    menu_pen.write("Press W: Wall Mode X: Wrap Mode",
                   align="center", font=("Consolas", 16, "normal"))
    menu_pen.goto(0, 10)
    menu_pen.write("Press SPACE to Start",
                   align="center", font=("Consolas", 18, "bold"))
    menu_pen.goto(0, -30)
    menu_pen.write("Arrow Keys: Move P: Pause Q: Quit",
                   align="center", font=("Consolas", 14, "normal"))
    menu_pen.goto(0, -70)
    menu_pen.write(f"Current: {STATE.difficulty} | {STATE.mode.title()} Mode",
                   align="center", font=("Consolas", 14, "italic"))

def show_pause_screen():
    """Display pause overlay."""
    msg_pen.clear()
    msg_pen.goto(0, 0)
    msg_pen.write("PAUSED", align="center", font=("Consolas", 32, "bold"))
    msg_pen.goto(0, -40)
    msg_pen.write("Press P to Resume", align="center", font=("Consolas", 16, "normal"))

def show_game_over_screen():
    """Display game over overlay."""
    msg_pen.clear()
    msg_pen.goto(0, 20)
    msg_pen.write("GAME OVER", align="center", font=("Consolas", 32, "bold"))
    msg_pen.goto(0, -20)
    msg_pen.write(f"Final Score: {STATE.score}", align="center", font=("Consolas", 18, "normal"))
    msg_pen.goto(0, -50)
    msg_pen.write("Press R: Restart M: Menu Q: Quit",
                  align="center", font=("Consolas", 14, "normal"))

# ---------------------------
# Game Logic Functions
# ---------------------------

def snap_to_grid(x: float, y: float) -> Tuple[int, int]:
    """Snap coordinates to grid."""
    gx = round(x / GRID_SIZE) * GRID_SIZE
    gy = round(y / GRID_SIZE) * GRID_SIZE
    return int(gx), int(gy)

def random_food_position() -> Tuple[int, int]:
    """Generate random food position not on snake."""
    while True:
        x = random.randint(
            (LEFT_BOUND + GRID_SIZE) // GRID_SIZE,
            (RIGHT_BOUND - GRID_SIZE) // GRID_SIZE
        ) * GRID_SIZE
        y = random.randint(
            (BOTTOM_BOUND + GRID_SIZE) // GRID_SIZE,
            (TOP_BOUND - GRID_SIZE) // GRID_SIZE
        ) * GRID_SIZE
        if (x, y) not in STATE.snake:
            return x, y

def create_segment() -> turtle.Turtle:
    """Create a new body segment turtle."""
    seg = turtle.Turtle()
    seg.speed(0)
    seg.shape("square")
    seg.color(COLOR_SNAKE_BODY)
    seg.penup()
    seg.shapesize(GRID_SIZE / 20 * 0.85, GRID_SIZE / 20 * 0.85)
    return seg

def move_snake():
    """Move snake head based on current direction."""
    if STATE.direction == "stop":
        return

    x, y = head.xcor(), head.ycor()

    if STATE.direction == "up":
        y += GRID_SIZE
    elif STATE.direction == "down":
        y -= GRID_SIZE
    elif STATE.direction == "left":
        x -= GRID_SIZE
    elif STATE.direction == "right":
        x += GRID_SIZE

    # Handle wall vs wrap mode
    if STATE.mode == MODE_WRAP:
        if x > RIGHT_BOUND:
            x = LEFT_BOUND + GRID_SIZE
        elif x < LEFT_BOUND:
            x = RIGHT_BOUND - GRID_SIZE
        if y > TOP_BOUND:
            y = BOTTOM_BOUND + GRID_SIZE
        elif y < BOTTOM_BOUND:
            y = TOP_BOUND - GRID_SIZE
    else:
        if x > RIGHT_BOUND or x < LEFT_BOUND or y > TOP_BOUND or y < BOTTOM_BOUND:
            trigger_game_over()
            return

    head.goto(x, y)
    STATE.snake.insert(0, snap_to_grid(x, y))

def check_collisions():
    """Check for food collision and self collision."""
    # Food collision
    if head.distance(food) < GRID_SIZE - 2:
        STATE.increase_score()
        food.goto(random_food_position())
        # Add new segment
        seg = create_segment()
        segments.append(seg)
    else:
        # Remove tail if no food eaten
        if len(STATE.snake) > 1:
            STATE.snake.pop()

    # Move body segments
    for i in range(len(segments)):
        x, y = STATE.snake[i + 1]
        segments[i].goto(x, y)

    # Self collision check
    if len(STATE.snake) > 3:
        for segment in STATE.snake[1:]:
            if STATE.snake[0] == segment:
                trigger_game_over()
                return

def trigger_game_over():
    """Set game over state and show screen."""
    STATE.game_over = True
    STATE.direction = "stop"
    show_game_over_screen()

def reset_game():
    """Reset game state and turtles for new round."""
    # Clear old segments
    for seg in segments:
        seg.goto(1000, 1000) # move off screen
        seg.hideturtle()
    segments.clear()

    STATE.reset_game_state()
    head.goto(0, 0)
    food.goto(random_food_position())
    clear_menu()
    update_score_display()

# ---------------------------
# Input Handlers
# ---------------------------

def go_up():
    if STATE.direction!= "down" and not STATE.paused and not STATE.game_over:
        STATE.next_direction = "up"

def go_down():
    if STATE.direction!= "up" and not STATE.paused and not STATE.game_over:
        STATE.next_direction = "down"

def go_left():
    if STATE.direction!= "right" and not STATE.paused and not STATE.game_over:
        STATE.next_direction = "left"

def go_right():
    if STATE.direction!= "left" and not STATE.paused and not STATE.game_over:
        STATE.next_direction = "right"

def toggle_pause():
    """Pause or resume game."""
    if STATE.game_over or STATE.in_menu:
        return
    STATE.paused = not STATE.paused
    if STATE.paused:
        show_pause_screen()
    else:
        msg_pen.clear()

def start_game():
    """Start game from menu."""
    if STATE.in_menu:
        STATE.in_menu = False
        reset_game()
        STATE.direction = "stop"
        clear_menu()
        draw_border()
        update_score_display()

def restart_game():
    """Restart after game over."""
    if STATE.game_over:
        reset_game()
        STATE.direction = "stop"

def return_to_menu():
    """Go back to main menu."""
    if STATE.game_over or STATE.paused:
        STATE.in_menu = True
        STATE.game_over = False
        STATE.paused = False
        reset_game()
        draw_main_menu()

def quit_game():
    """Close the game window."""
    screen.bye()

def set_easy():
    if STATE.in_menu:
        STATE.difficulty = "Easy"
        STATE.delay = DIFFICULTY_SETTINGS["Easy"]["speed"]
        draw_main_menu()

def set_medium():
    if STATE.in_menu:
        STATE.difficulty = "Medium"
        STATE.delay = DIFFICULTY_SETTINGS["Medium"]["speed"]
        draw_main_menu()

def set_hard():
    if STATE.in_menu:
        STATE.difficulty = "Hard"
        STATE.delay = DIFFICULTY_SETTINGS["Hard"]["speed"]
        draw_main_menu()

def set_wall_mode():
    if STATE.in_menu:
        STATE.mode = MODE_WALL
        draw_main_menu()

def set_wrap_mode():
    if STATE.in_menu:
        STATE.mode = MODE_WRAP
        draw_main_menu()

# ---------------------------
# Main Game Loop
# ---------------------------

def game_loop():
    """Main update loop for the game."""
    if not STATE.in_menu and not STATE.paused and not STATE.game_over:
        # Update direction from buffered input
        if STATE.next_direction!= "stop":
            STATE.direction = STATE.next_direction

        move_snake()
        check_collisions()
        update_score_display()

    screen.update()
    screen.ontimer(game_loop, int(STATE.delay * 1000))

def setup_keybindings():
    """Bind all keyboard controls."""
    screen.listen()
    screen.onkeypress(go_up, "Up")
    screen.onkeypress(go_down, "Down")
    screen.onkeypress(go_left, "Left")
    screen.onkeypress(go_right, "Right")
    screen.onkeypress(toggle_pause, "p")
    screen.onkeypress(toggle_pause, "P")
    screen.onkeypress(start_game, "space")
    screen.onkeypress(restart_game, "r")
    screen.onkeypress(restart_game, "R")
    screen.onkeypress(return_to_menu, "m")
    screen.onkeypress(return_to_menu, "M")
    screen.onkeypress(quit_game, "q")
    screen.onkeypress(quit_game, "Q")
    screen.onkeypress(set_easy, "1")
    screen.onkeypress(set_medium, "2")
    screen.onkeypress(set_hard, "3")
    screen.onkeypress(set_wall_mode, "w")
    screen.onkeypress(set_wall_mode, "W")
    screen.onkeypress(set_wrap_mode, "x")
    screen.onkeypress(set_wrap_mode, "X")

# ---------------------------
# Main Entry
# ---------------------------

def main():
    """Initialize and run the game."""
    draw_border()
    draw_main_menu()
    setup_keybindings()
    food.goto(random_food_position())
    game_loop()
    screen.mainloop()

if __name__ == "__main__":
    try:
        main()
    except turtle.Terminator:
        print("Game window closed.")
    except Exception as e:
        print(f"An error occurred: {e}")

# ---------------------------
# End of File
# ---------------------------
# Total lines: ~400
# Features:
# 1. Main menu with difficulty select: Easy, Medium, Hard
# 2. Two modes: Wall collision or Wrap around
# 3. Score tracking with difficulty multiplier
# 4. High score persistence during session
# 5. Pause and resume functionality
# 6. Game over screen with restart option
# 7. Grid-based movement for clean alignment
# 8. Snake body grows on food consumption
# 9. Self collision detection
# 10. Visual border and color theming
# 11. Buffered direction input to prevent instant reverse
# 12. Random food placement avoiding snake body
# 13. Keyboard controls: arrows, P, R, M, Q, 1-3, W, X
# 14. Smooth animation with configurable delay
# 15. Clean reset without memory leaks