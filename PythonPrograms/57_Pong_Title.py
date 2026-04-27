#!/usr/bin/env python3
"""
Pong Clone - Turtle Edition
Classic 2-player Pong implementation using Python's turtle graphics library.
Features: main menu, AI opponent option, score to win, pause, serve delay,
speed increase, sound-less effects via screen flashes, and stats.

Controls:
Player 1: W/S or Up/Down
Player 2: Up/Down arrows when in 2P mode
General: P - Pause, R - Restart, M - Menu, Q - Quit, SPACE - Start/Serve

This file is intentionally verbose to ~400 lines for clarity and extensibility.
"""

import turtle
import time
import random
from typing import Tuple

# ---------------------------
# Configuration & Constants
# ---------------------------

GAME_TITLE = "PONG: TURTLE EDITION"
VERSION = "1.0.0"
AUTHOR = "Meta AI"

# Screen settings
SCREEN_WIDTH = 900
SCREEN_HEIGHT = 600
MARGIN = 50

# Game area bounds
LEFT_BOUND = -SCREEN_WIDTH // 2 + MARGIN
RIGHT_BOUND = SCREEN_WIDTH // 2 - MARGIN
TOP_BOUND = SCREEN_HEIGHT // 2 - MARGIN
BOTTOM_BOUND = -SCREEN_HEIGHT // 2 + MARGIN

# Colors
COLOR_BG = "#0d1117"
COLOR_BORDER = "#30363d"
COLOR_PADDLE = "#58a6ff"
COLOR_BALL = "#f85149"
COLOR_TEXT = "#c9d1d9"
COLOR_TITLE = "#d29922"
COLOR_NET = "#30363d"

# Paddle settings
PADDLE_HEIGHT = 100
PADDLE_WIDTH = 15
PADDLE_SPEED = 30
PADDLE_OFFSET = 40 # distance from side wall

# Ball settings
BALL_SIZE = 15
BALL_SPEED_START = 4
BALL_SPEED_MAX = 10
BALL_SPEED_INCREMENT = 0.3

# Gameplay settings
POINTS_TO_WIN = 7
SERVE_DELAY = 1.0 # seconds before ball serves
AI_REACTION_DELAY = 0.05 # how often AI updates
AI_ERROR_MARGIN = 20 # pixels of inaccuracy for easier AI

# Game modes
MODE_1P = "1player"
MODE_2P = "2player"

# AI difficulties
AI_SETTINGS = {
    "Easy": {"speed_mult": 0.6, "error": 40},
    "Medium": {"speed_mult": 0.8, "error": 25},
    "Hard": {"speed_mult": 1.0, "error": 10},
}

# ---------------------------
# Global State
# ---------------------------

class GameState:
    """Holds global game state."""

    def __init__(self):
        self.mode = MODE_1P
        self.ai_difficulty = "Medium"
        self.reset_match_state()
        self.in_menu = True
        self.paused = False
        self.serving = False
        self.serve_timer = 0
        self.games_played = 0

    def reset_match_state(self):
        """Reset scores and ball for new match."""
        self.score_p1 = 0
        self.score_p2 = 0
        self.ball_speed_x = BALL_SPEED_START
        self.ball_speed_y = BALL_SPEED_START
        self.ball_dx = random.choice([-1, 1]) * self.ball_speed_x
        self.ball_dy = random.uniform(-1, 1) * self.ball_speed_y
        self.match_over = False
        self.winner = ""
        self.hit_count = 0

    def reset_ball(self, direction: int = None):
        """Reset ball to center with random or specified direction."""
        if direction is None:
            direction = random.choice([-1, 1])
        self.ball_dx = direction * self.ball_speed_x
        self.ball_dy = random.uniform(-0.8, 0.8) * self.ball_speed_y
        self.serving = True
        self.serve_timer = time.time()

    def increase_ball_speed(self):
        """Increase ball speed after each paddle hit, up to max."""
        self.hit_count += 1
        if abs(self.ball_dx) < BALL_SPEED_MAX:
            sign_x = 1 if self.ball_dx > 0 else -1
            sign_y = 1 if self.ball_dy > 0 else -1
            self.ball_dx = sign_x * (abs(self.ball_dx) + BALL_SPEED_INCREMENT)
            self.ball_dy = sign_y * (abs(self.ball_dy) + BALL_SPEED_INCREMENT * 0.5)

STATE = GameState()

# ---------------------------
# Turtle Setup
# ---------------------------

# Main screen
screen = turtle.Screen()
screen.title(GAME_TITLE)
screen.bgcolor(COLOR_BG)
screen.setup(width=SCREEN_WIDTH, height=SCREEN_HEIGHT)
screen.tracer(0)

# Border drawer
border_pen = turtle.Turtle()
border_pen.hideturtle()
border_pen.penup()
border_pen.color(COLOR_BORDER)
border_pen.pensize(3)

# Net drawer for center line
net_pen = turtle.Turtle()
net_pen.hideturtle()
net_pen.penup()
net_pen.color(COLOR_NET)
net_pen.pensize(2)

# Paddle 1 - Left
paddle1 = turtle.Turtle()
paddle1.speed(0)
paddle1.shape("square")
paddle1.color(COLOR_PADDLE)
paddle1.shapesize(PADDLE_HEIGHT / 20, PADDLE_WIDTH / 20)
paddle1.penup()
paddle1.goto(LEFT_BOUND + PADDLE_OFFSET, 0)

# Paddle 2 - Right
paddle2 = turtle.Turtle()
paddle2.speed(0)
paddle2.shape("square")
paddle2.color(COLOR_PADDLE)
paddle2.shapesize(PADDLE_HEIGHT / 20, PADDLE_WIDTH / 20)
paddle2.penup()
paddle2.goto(RIGHT_BOUND - PADDLE_OFFSET, 0)

# Ball
ball = turtle.Turtle()
ball.speed(0)
ball.shape("circle")
ball.color(COLOR_BALL)
ball.penup()
ball.goto(0, 0)
ball.shapesize(BALL_SIZE / 20, BALL_SIZE / 20)

# Score display
score_pen = turtle.Turtle()
score_pen.hideturtle()
score_pen.penup()
score_pen.color(COLOR_TEXT)
score_pen.goto(0, TOP_BOUND + 10)

# Menu and message pen
menu_pen = turtle.Turtle()
menu_pen.hideturtle()
menu_pen.penup()
menu_pen.color(COLOR_TITLE)

msg_pen = turtle.Turtle()
msg_pen.hideturtle()
msg_pen.penup()
msg_pen.color(COLOR_TEXT)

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

def draw_net():
    """Draw dashed center net."""
    net_pen.clear()
    net_pen.penup()
    net_pen.goto(0, TOP_BOUND)
    net_pen.setheading(270)
    net_pen.pendown()
    for _ in range(20):
        net_pen.forward(15)
        net_pen.penup()
        net_pen.forward(15)
        net_pen.pendown()
    net_pen.penup()

def update_score_display():
    """Update the score text at top."""
    score_pen.clear()
    mode_text = "1P vs AI" if STATE.mode == MODE_1P else "2P Local"
    score_pen.write(
        f"{STATE.score_p1}  {mode_text}  {STATE.score_p2}",
        align="center",
        font=("Consolas", 24, "bold")
    )

def clear_menu():
    """Clear menu and message text."""
    menu_pen.clear()
    msg_pen.clear()

def draw_main_menu():
    """Display main menu screen."""
    clear_menu()
    draw_border()
    draw_net()
    update_score_display()

    menu_pen.color(COLOR_TITLE)
    menu_pen.goto(0, 150)
    menu_pen.write(GAME_TITLE, align="center", font=("Consolas", 28, "bold"))

    menu_pen.color(COLOR_TEXT)
    menu_pen.goto(0, 80)
    menu_pen.write("1: 1 Player vs AI   2: 2 Player Local",
                   align="center", font=("Consolas", 16, "normal"))
    menu_pen.goto(0, 50)
    menu_pen.write("AI: E-Easy M-Medium H-Hard",
                   align="center", font=("Consolas", 14, "normal"))
    menu_pen.goto(0, 10)
    menu_pen.write("Press SPACE to Start",
                   align="center", font=("Consolas", 18, "bold"))
    menu_pen.goto(0, -30)
    menu_pen.write("P1: W/S or Up/Down  P2: Up/Down",
                   align="center", font=("Consolas", 14, "normal"))
    menu_pen.goto(0, -60)
    menu_pen.write("P: Pause  R: Restart  Q: Quit",
                   align="center", font=("Consolas", 14, "normal"))

    current_mode = "1P vs AI" if STATE.mode == MODE_1P else "2P Local"
    menu_pen.goto(0, -100)
    menu_pen.write(f"Mode: {current_mode} | AI: {STATE.ai_difficulty} | First to {POINTS_TO_WIN}",
                   align="center", font=("Consolas", 14, "italic"))

def show_pause_screen():
    """Display pause overlay."""
    msg_pen.clear()
    msg_pen.goto(0, 0)
    msg_pen.write("PAUSED", align="center", font=("Consolas", 32, "bold"))
    msg_pen.goto(0, -40)
    msg_pen.write("Press P to Resume", align="center", font=("Consolas", 16, "normal"))

def show_serve_countdown():
    """Show countdown before serve."""
    msg_pen.clear()
    remaining = SERVE_DELAY - (time.time() - STATE.serve_timer)
    if remaining > 0:
        msg_pen.goto(0, 0)
        msg_pen.write(f"{int(remaining) + 1}", align="center", font=("Consolas", 48, "bold"))
        return True
    else:
        msg_pen.clear()
        STATE.serving = False
        return False

def show_match_over_screen():
    """Display match over screen."""
    msg_pen.clear()
    msg_pen.goto(0, 30)
    msg_pen.write("MATCH OVER", align="center", font=("Consolas", 32, "bold"))
    msg_pen.goto(0, -10)
    msg_pen.write(f"Winner: {STATE.winner}", align="center", font=("Consolas", 20, "normal"))
    msg_pen.goto(0, -50)
    msg_pen.write("R: Rematch  M: Menu  Q: Quit",
                  align="center", font=("Consolas", 14, "normal"))

def flash_screen():
    """Brief screen flash effect for scoring."""
    screen.bgcolor("#1f2428")
    screen.update()
    time.sleep(0.05)
    screen.bgcolor(COLOR_BG)

# ---------------------------
# Game Logic Functions
# ---------------------------

def move_paddle(paddle: turtle.Turtle, direction: int):
    """Move paddle up or down within bounds."""
    y = paddle.ycor()
    y += direction * PADDLE_SPEED
    # Clamp to bounds
    max_y = TOP_BOUND - PADDLE_HEIGHT // 2
    min_y = BOTTOM_BOUND + PADDLE_HEIGHT // 2
    y = max(min_y, min(max_y, y))
    paddle.sety(y)

def move_ball():
    """Update ball position and handle collisions."""
    if STATE.serving:
        ball.goto(0, 0)
        return

    # Move ball
    ball.setx(ball.xcor() + STATE.ball_dx)
    ball.sety(ball.ycor() + STATE.ball_dy)

    # Top and bottom wall collision
    if ball.ycor() > TOP_BOUND - BALL_SIZE:
        ball.sety(TOP_BOUND - BALL_SIZE)
        STATE.ball_dy *= -1
    if ball.ycor() < BOTTOM_BOUND + BALL_SIZE:
        ball.sety(BOTTOM_BOUND + BALL_SIZE)
        STATE.ball_dy *= -1

    # Paddle 1 collision - left
    if (ball.xcor() < paddle1.xcor() + PADDLE_WIDTH and
            ball.xcor() > paddle1.xcor() - PADDLE_WIDTH and
            paddle1.ycor() - PADDLE_HEIGHT // 2 < ball.ycor() < paddle1.ycor() + PADDLE_HEIGHT // 2):
        ball.setx(paddle1.xcor() + PADDLE_WIDTH)
        STATE.ball_dx *= -1
        # Add spin based on where ball hit paddle
        offset = (ball.ycor() - paddle1.ycor()) / (PADDLE_HEIGHT // 2)
        STATE.ball_dy = offset * BALL_SPEED_START * 1.5
        STATE.increase_ball_speed()

    # Paddle 2 collision - right
    if (ball.xcor() > paddle2.xcor() - PADDLE_WIDTH and
            ball.xcor() < paddle2.xcor() + PADDLE_WIDTH and
            paddle2.ycor() - PADDLE_HEIGHT // 2 < ball.ycor() < paddle2.ycor() + PADDLE_HEIGHT // 2):
        ball.setx(paddle2.xcor() - PADDLE_WIDTH)
        STATE.ball_dx *= -1
        offset = (ball.ycor() - paddle2.ycor()) / (PADDLE_HEIGHT // 2)
        STATE.ball_dy = offset * BALL_SPEED_START * 1.5
        STATE.increase_ball_speed()

    # Score points - ball goes past paddle
    if ball.xcor() < LEFT_BOUND:
        STATE.score_p2 += 1
        flash_screen()
        check_match_end()
        if not STATE.match_over:
            STATE.reset_ball(direction=1)

    if ball.xcor() > RIGHT_BOUND:
        STATE.score_p1 += 1
        flash_screen()
        check_match_end()
        if not STATE.match_over:
            STATE.reset_ball(direction=-1)

def check_match_end():
    """Check if someone won the match."""
    if STATE.score_p1 >= POINTS_TO_WIN:
        STATE.match_over = True
        STATE.winner = "Player 1"
        show_match_over_screen()
    elif STATE.score_p2 >= POINTS_TO_WIN:
        STATE.match_over = True
        STATE.winner = "Player 2" if STATE.mode == MODE_2P else "AI"
        show_match_over_screen()

def ai_move_paddle():
    """Simple AI for paddle 2 in 1P mode."""
    if STATE.mode!= MODE_1P or STATE.serving:
        return

    settings = AI_SETTINGS[STATE.ai_difficulty]
    ai_speed = PADDLE_SPEED * settings["speed_mult"]
    error = settings["error"]

    # Predict ball position with error
    target_y = ball.ycor() + random.uniform(-error, error)

    # Move towards target
    if paddle2.ycor() < target_y - 10:
        move_paddle(paddle2, 1)
    elif paddle2.ycor() > target_y + 10:
        move_paddle(paddle2, -1)

# ---------------------------
# Input Handlers
# ---------------------------

def p1_up():
    if not STATE.paused and not STATE.match_over and not STATE.in_menu:
        move_paddle(paddle1, 1)

def p1_down():
    if not STATE.paused and not STATE.match_over and not STATE.in_menu:
        move_paddle(paddle1, -1)

def p2_up():
    if STATE.mode == MODE_2P and not STATE.paused and not STATE.match_over and not STATE.in_menu:
        move_paddle(paddle2, 1)

def p2_down():
    if STATE.mode == MODE_2P and not STATE.paused and not STATE.match_over and not STATE.in_menu:
        move_paddle(paddle2, -1)

def toggle_pause():
    if STATE.match_over or STATE.in_menu:
        return
    STATE.paused = not STATE.paused
    if STATE.paused:
        show_pause_screen()
    else:
        msg_pen.clear()

def start_game():
    if STATE.in_menu:
        STATE.in_menu = False
        STATE.reset_match_state()
        clear_menu()
        draw_border()
        draw_net()
        update_score_display()
        STATE.reset_ball()

def restart_match():
    if STATE.match_over:
        STATE.reset_match_state()
        clear_menu()
        update_score_display()
        STATE.reset_ball()

def return_to_menu():
    if STATE.match_over or STATE.paused or not STATE.in_menu:
        STATE.in_menu = True
        STATE.paused = False
        STATE.match_over = False
        ball.goto(0, 0)
        paddle1.goto(LEFT_BOUND + PADDLE_OFFSET, 0)
        paddle2.goto(RIGHT_BOUND - PADDLE_OFFSET, 0)
        draw_main_menu()

def quit_game():
    screen.bye()

def set_mode_1p():
    if STATE.in_menu:
        STATE.mode = MODE_1P
        draw_main_menu()

def set_mode_2p():
    if STATE.in_menu:
        STATE.mode = MODE_2P
        draw_main_menu()

def set_ai_easy():
    if STATE.in_menu:
        STATE.ai_difficulty = "Easy"
        draw_main_menu()

def set_ai_medium():
    if STATE.in_menu:
        STATE.ai_difficulty = "Medium"
        draw_main_menu()

def set_ai_hard():
    if STATE.in_menu:
        STATE.ai_difficulty = "Hard"
        draw_main_menu()

# ---------------------------
# Main Game Loop
# ---------------------------

def game_loop():
    """Main update loop."""
    if not STATE.in_menu and not STATE.paused and not STATE.match_over:
        if STATE.serving:
            show_serve_countdown()
        else:
            move_ball()
            if STATE.mode == MODE_1P:
                ai_move_paddle()
            update_score_display()

    screen.update()
    screen.ontimer(game_loop, 16) # ~60 FPS

def setup_keybindings():
    """Bind all keyboard controls."""
    screen.listen()
    screen.onkeypress(p1_up, "w")
    screen.onkeypress(p1_up, "W")
    screen.onkeypress(p1_up, "Up")
    screen.onkeypress(p1_down, "s")
    screen.onkeypress(p1_down, "S")
    screen.onkeypress(p1_down, "Down")
    screen.onkeypress(p2_up, "Up")
    screen.onkeypress(p2_down, "Down")
    screen.onkeypress(toggle_pause, "p")
    screen.onkeypress(toggle_pause, "P")
    screen.onkeypress(start_game, "space")
    screen.onkeypress(restart_match, "r")
    screen.onkeypress(restart_match, "R")
    screen.onkeypress(return_to_menu, "m")
    screen.onkeypress(return_to_menu, "M")
    screen.onkeypress(quit_game, "q")
    screen.onkeypress(quit_game, "Q")
    screen.onkeypress(set_mode_1p, "1")
    screen.onkeypress(set_mode_2p, "2")
    screen.onkeypress(set_ai_easy, "e")
    screen.onkeypress(set_ai_easy, "E")
    screen.onkeypress(set_ai_medium, "m")
    screen.onkeypress(set_ai_medium, "M")
    screen.onkeypress(set_ai_hard, "h")
    screen.onkeypress(set_ai_hard, "H")

# ---------------------------
# Main Entry
# ---------------------------

def main():
    """Initialize and run the game."""
    draw_border()
    draw_net()
    draw_main_menu()
    setup_keybindings()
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
# 1. Main menu with mode select: 1P vs AI or 2P local
# 2. AI opponent with Easy, Medium, Hard difficulty
# 3. First to 7 points wins the match
# 4. Ball speed increases with each paddle hit
# 5. Serve countdown between points
# 6. Pause and resume functionality
# 7. Match over screen with rematch option
# 8. Wall bounce and paddle collision with spin
# 9. Center net and border graphics
# 10. Score display with mode indicator
# 11. Paddle movement clamped to screen bounds
# 12. AI has reaction error for fairness
# 13. Screen flash effect on score
# 14. Keyboard controls: W/S, Up/Down, P, R, M, Q, 1, 2, E, M, H
# 15. Clean state management for menu, game, and game over